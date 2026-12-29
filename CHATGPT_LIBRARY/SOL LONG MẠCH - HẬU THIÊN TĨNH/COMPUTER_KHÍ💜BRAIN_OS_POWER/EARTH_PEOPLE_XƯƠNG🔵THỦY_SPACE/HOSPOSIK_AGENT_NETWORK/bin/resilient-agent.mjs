#!/usr/bin/env node
/**
 * HOSPOSIK multi-route client.
 *
 * Safety invariant: fail over before a write only while the health probe or
 * idempotent registration is failing. Once a memory POST has been attempted,
 * never send that event to a second independent database automatically:
 * record DELIVERY_UNKNOWN and require readback/reconciliation.
 *
 * Route endpoints and credentials are supplied through environment variables.
 * No access token or cookie is persisted in this source repository.
 */
import {
  appendFileSync, chmodSync, existsSync, mkdirSync, readFileSync,
  openSync, writeSync, fsyncSync, closeSync
} from 'node:fs';
import {dirname, join, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {randomUUID} from 'node:crypto';

const ROOT=resolve(dirname(fileURLToPath(import.meta.url)),'..');
const DEFAULT_LOCAL='http://127.0.0.1:8788';
const DEFAULT_TOKEN_FILE=join(ROOT,'data','agent.token');
const DEFAULT_OUTBOX=join(ROOT,'data','outbox.jsonl');
const RETRYABLE_HTTP=new Set([408,425,429,500,502,503,504]);
const SECRET_KEYS=new Set([
  'password','passwd','cookie','setcookie','authorization','apikey',
  'accesstoken','refreshtoken','privatekey','secret','biometricraw',
  'fingerprintraw','facialraw','irisraw'
]);
const sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms));

function fail(message){throw new Error(message);}
function ensureAgent(value){
  if(typeof value!=='string'||!/^[a-z][a-z0-9_-]{1,62}$/.test(value))fail('Invalid agent identifier');
  return value;
}
function ensureJsonSafe(value,prefix=''){
  if(Array.isArray(value)){value.forEach((item,index)=>ensureJsonSafe(item,prefix+'['+index+']'));return;}
  if(value&&typeof value==='object'){
    for(const [key,child] of Object.entries(value)){
      const normalized=key.toLowerCase().replace(/[^a-z0-9]/g,'');
      if(SECRET_KEYS.has(normalized))fail('Sensitive field refused in event data: '+prefix+key);
      ensureJsonSafe(child,prefix+key+'.');
    }
  }
}
function parseRoute(id,raw,priority,tokenEnv){
  if(!raw)return null;
  let url;
  try{url=new URL(raw);}catch{fail('Invalid URL for route '+id);}
  if(!['http:','https:'].includes(url.protocol)||url.username||url.password||url.search||url.hash)
    fail('Route '+id+' must be a clean HTTP(S) base URL without embedded credentials/query/fragment');
  url.pathname=url.pathname.replace(/\/+$/,'');
  return {id,baseUrl:url.toString().replace(/\/$/,''),priority,tokenEnv};
}
export function buildRoutes(env=process.env){
  const routes=[
    parseRoute('local',env.HOSPOSIK_LOCAL_URL||DEFAULT_LOCAL,10,'HOSPOSIK_LOCAL_TOKEN'),
    parseRoute('cloudflare_primary',env.HOSPOSIK_CLOUDFLARE_URL,20,'HOSPOSIK_CLOUDFLARE_TOKEN'),
    parseRoute('backup_1',env.HOSPOSIK_BACKUP_1_URL,30,'HOSPOSIK_BACKUP_1_TOKEN'),
    parseRoute('backup_2',env.HOSPOSIK_BACKUP_2_URL,40,'HOSPOSIK_BACKUP_2_TOKEN')
  ].filter(Boolean).sort((a,b)=>a.priority-b.priority);
  if(routes.length===0)fail('No HOSPOSIK routes configured');
  return routes;
}
function tokenFor(route,env=process.env){
  const direct=env[route.tokenEnv]||env.HOSPOSIK_TOKEN;
  if(direct&&direct.length>=32)return direct;
  if(route.id==='local'){
    const path=resolve(env.HOSPOSIK_TOKEN_FILE||DEFAULT_TOKEN_FILE);
    if(existsSync(path)){
      const value=readFileSync(path,'utf8').trim();
      if(value.length>=32)return value;
    }
  }
  fail('Missing route credential for '+route.id+'; configure '+route.tokenEnv+' in the OS secret store');
}
function outboxPath(env=process.env){return resolve(env.HOSPOSIK_OUTBOX_FILE||DEFAULT_OUTBOX);}
function durableAppend(path,row){
  mkdirSync(dirname(path),{recursive:true,mode:0o700});
  const fd=openSync(path,'a',0o600);
  try{
    writeSync(fd,JSON.stringify(row)+'\n',null,'utf8');
    fsyncSync(fd);
  }finally{closeSync(fd);}
  try{chmodSync(path,0o600);}catch{}
}
function journalState(path){
  if(!existsSync(path))return {events:[],eventById:new Map(),receipts:new Map(),unknown:new Map()};
  const rows=readFileSync(path,'utf8').split(/\r?\n/).filter(Boolean).map((line,index)=>{
    try{return JSON.parse(line);}catch{fail('Outbox journal parse failure at line '+(index+1));}
  });
  const events=rows.filter(row=>row.type==='EVENT');
  const eventById=new Map();
  for(const row of events){
    const prior=eventById.get(row.event_id);
    if(prior&&JSON.stringify(prior.event)!==JSON.stringify(row.event))
      fail('Outbox event ID collision in journal: '+row.event_id);
    eventById.set(row.event_id,row);
  }
  const receipts=new Map(rows.filter(row=>row.type==='RECEIPT').map(row=>[row.event_id,row]));
  const unknown=new Map(rows.filter(row=>row.type==='DELIVERY_UNKNOWN').map(row=>[row.event_id,row]));
  return {events:[...eventById.values()],eventById,receipts,unknown};
}
function routePath(route,path){return route.baseUrl+path;}
async function requestJson(route,path,{method='GET',body,token,timeoutMs=4500}={}){
  const headers={'accept':'application/json'};
  if(token)headers.authorization='Bearer '+token;
  if(body!==undefined)headers['content-type']='application/json';
  const response=await fetch(routePath(route,path),{
    method,headers,
    ...(body===undefined?{}:{body:JSON.stringify(body)}),
    signal:AbortSignal.timeout(timeoutMs)
  });
  const raw=await response.text();
  let data=null;
  try{data=raw?JSON.parse(raw):null;}catch{}
  return {status:response.status,ok:response.ok,data,raw:raw.slice(0,3000)};
}
export async function inspectRoutes(routes=buildRoutes(),env=process.env,fetcher=requestJson){
  const observed=[];
  for(const route of routes){
    try{
      const result=await fetcher(route,'/health',{timeoutMs:3500});
      observed.push({route_id:route.id,base_url:route.baseUrl,status:result.status,healthy:result.status===200});
    }catch(error){
      observed.push({route_id:route.id,base_url:route.baseUrl,healthy:false,error:error.cause?.code||error.name||String(error)});
    }
  }
  return observed;
}
async function chooseRoute(routes,env,fetcher){
  const probes=[];
  for(const route of routes){
    try{
      const result=await fetcher(route,'/health',{timeoutMs:3500});
      probes.push({route_id:route.id,status:result.status});
      if(result.status===200)return {route,probes};
      if(result.status===401||result.status===403)fail('Health authorization blocked on '+route.id);
      if(!RETRYABLE_HTTP.has(result.status))fail('Health endpoint rejected on '+route.id+' with HTTP '+result.status);
    }catch(error){
      if(error.message?.startsWith('Health '))throw error;
      probes.push({route_id:route.id,error:error.cause?.code||error.name||String(error)});
    }
  }
  return {route:null,probes};
}
async function registerOn(route,agent,token,fetcher=requestJson){
  return fetcher(route,'/v1/agents/register',{method:'POST',token,body:{agent,capabilities:['memory','messages','routing']}});
}
function appendReceipt(path,eventId,routeId,serverEventId,response){
  durableAppend(path,{
    type:'RECEIPT',event_id:eventId,route_id:routeId,
    server_event_id:serverEventId,recorded_at:new Date().toISOString(),
    http_status:response.status,raw_response:response.raw
  });
}
async function deliverQueuedEvent({eventId,event,path,routes,env,fetcher}){
  const probes=[];
  let route=null,token=null;
  // Route selection includes an idempotent registration preflight.
  // A registration may be retried on another route; a memory POST may not.
  for(const candidate of routes){
    let health;
    try{health=await fetcher(candidate,'/health',{timeoutMs:3500});}
    catch(error){
      probes.push({route_id:candidate.id,stage:'HEALTH',error:error.cause?.code||error.name||String(error)});
      continue;
    }
    probes.push({route_id:candidate.id,stage:'HEALTH',status:health.status});
    if(health.status!==200){
      if(health.status===401||health.status===403)
        return {status:'AUTH_BLOCKED',event_id:eventId,route_id:candidate.id,http_status:health.status,outbox:path,probes};
      continue;
    }
    let candidateToken;
    try{candidateToken=tokenFor(candidate,env);}
    catch(error){
      probes.push({route_id:candidate.id,stage:'CREDENTIAL',error:error.message});
      continue;
    }
    let registration;
    try{registration=await registerOn(candidate,event.agent,candidateToken,fetcher);}
    catch(error){
      probes.push({route_id:candidate.id,stage:'REGISTER',error:error.cause?.code||error.name||String(error)});
      continue;
    }
    if(registration.status===200){route=candidate;token=candidateToken;break;}
    probes.push({route_id:candidate.id,stage:'REGISTER',status:registration.status,raw_response:registration.raw});
    if(registration.status===401||registration.status===403)
      return {status:'AUTH_BLOCKED',event_id:eventId,route_id:candidate.id,http_status:registration.status,outbox:path,probes};
    // Registration is an idempotent upsert; trying a separate route is safe.
  }
  if(!route)return {status:'QUEUED_OFFLINE_OR_UNAUTHORIZED',event_id:eventId,outbox:path,probes};

  // From this point onward the memory request may have reached an independent DB.
  // Never switch to a second route on ambiguous failure; that risks split-brain writes.
  try{
    const response=await fetcher(route,'/v1/memory/events',{method:'POST',token,body:event,timeoutMs:6500});
    if(response.status===200||response.status===201){
      const serverEventId=response.data?.event?.id??null;
      appendReceipt(path,eventId,route.id,serverEventId,response);
      return {status:'DELIVERED_AND_RECORDED',event_id:eventId,server_event_id:serverEventId,route_id:route.id,outbox:path,probes};
    }
    durableAppend(path,{
      type:'DELIVERY_UNKNOWN',event_id:eventId,route_id:route.id,
      recorded_at:new Date().toISOString(),http_status:response.status,raw_response:response.raw,
      reason:'POST response was not a success; do not fail over automatically'
    });
    return {status:response.status===401||response.status===403?'AUTH_BLOCKED':'DELIVERY_UNKNOWN',
      event_id:eventId,route_id:route.id,http_status:response.status,outbox:path,probes};
  }catch(error){
    durableAppend(path,{
      type:'DELIVERY_UNKNOWN',event_id:eventId,route_id:route.id,
      recorded_at:new Date().toISOString(),error:error.cause?.code||error.name||String(error),
      reason:'POST may have reached the server; do not fail over automatically'
    });
    return {status:'DELIVERY_UNKNOWN',event_id:eventId,route_id:route.id,error:error.cause?.code||error.name||String(error),outbox:path,probes};
  }
}
export async function writeMemory({agent,kind,text,meta={},eventId=randomUUID(),routes=buildRoutes(),env=process.env,fetcher=requestJson}){
  ensureAgent(agent);
  if(typeof kind!=='string'||!kind||kind.length>64)fail('Invalid memory kind');
  if(typeof text!=='string'||Buffer.byteLength(text)>16384)fail('Memory text must be <= 16 KiB');
  ensureJsonSafe(meta);
  if(!meta||Array.isArray(meta)||typeof meta!=='object')fail('meta must be a JSON object');
  if(typeof eventId!=='string'||eventId.length<8||eventId.length>96)fail('eventId must be 8..96 characters');
  const path=outboxPath(env);
  const event={agent,kind,text,meta,dedupe:eventId};
  const journal=journalState(path);
  const existing=journal.eventById.get(eventId);
  if(existing){
    if(JSON.stringify(existing.event)!==JSON.stringify(event))
      fail('EVENT_ID_COLLISION: an existing outbox ID has different payload bytes: '+eventId);
    const receipt=journal.receipts.get(eventId);
    if(receipt)return {status:'ALREADY_DELIVERED',event_id:eventId,route_id:receipt.route_id,server_event_id:receipt.server_event_id,outbox:path};
    const uncertain=journal.unknown.get(eventId);
    if(uncertain)return {status:'DELIVERY_UNKNOWN',event_id:eventId,route_id:uncertain.route_id,outbox:path,reason:'Prior ambiguous write must be reconciled by readback before retry'};
    return deliverQueuedEvent({eventId,event,path,routes,env,fetcher});
  }
  durableAppend(path,{type:'EVENT',event_id:eventId,event,created_at:new Date().toISOString()});
  return deliverQueuedEvent({eventId,event,path,routes,env,fetcher});
}
export async function flushOutbox({routes=buildRoutes(),env=process.env,fetcher=requestJson}={}){
  const path=outboxPath(env);
  const pending=pendingOutbox(env);
  const receipts=[];
  for(const row of pending){
    const receipt=await deliverQueuedEvent({
      eventId:row.event_id,event:row.event,path,routes,env,fetcher
    });
    receipts.push(receipt);
    if(receipt.status!=='DELIVERED_AND_RECORDED')break;
  }
  const remaining=pendingOutbox(env).length;
  return {
    status:remaining===0?'OUTBOX_EMPTY':receipts.length?'FLUSH_INCOMPLETE':'QUEUED_OFFLINE',
    delivered:receipts.filter(x=>x.status==='DELIVERED_AND_RECORDED').length,
    remaining,
    receipts,
    outbox:path
  };
}
export async function readHistory({agent,after=0,routes=buildRoutes(),env=process.env,fetcher=requestJson}){
  ensureAgent(agent);
  if(!Number.isSafeInteger(after)||after<0)fail('after must be a non-negative integer');
  const probes=[];
  for(const route of routes){
    let health;
    try{health=await fetcher(route,'/health',{timeoutMs:3500});}
    catch(error){probes.push({route_id:route.id,error:error.cause?.code||error.name});continue;}
    probes.push({route_id:route.id,status:health.status});
    if(health.status!==200)continue;
    let token;
    try{token=tokenFor(route,env);}catch(error){return {status:'CREDENTIAL_MISSING',route_id:route.id,error:error.message,probes};}
    try{
      const data=await fetcher(route,'/v1/memory/events?agent='+encodeURIComponent(agent)+'&after='+after,{token,timeoutMs:6500});
      if(data.status===200)return {status:'READBACK',route_id:route.id,events:data.data?.events||[],probes};
      if(data.status===401||data.status===403)return {status:'AUTH_BLOCKED',route_id:route.id,http_status:data.status,probes};
    }catch{}
  }
  return {status:'NO_ROUTE_AVAILABLE',probes};
}
export function pendingOutbox(env=process.env){
  const path=outboxPath(env);
  const state=journalState(path);
  return state.events.filter(row=>!state.receipts.has(row.event_id)&&!state.unknown.has(row.event_id))
    .map(row=>({event_id:row.event_id,event:row.event,created_at:row.created_at}));
}
async function main(){
  const [command,...args]=process.argv.slice(2);
  const routes=buildRoutes();
  if(command==='probe'){
    const result=await inspectRoutes(routes);
    console.log(JSON.stringify(result,null,2));return;
  }
  if(command==='remember'){
    const [agent,kind,...words]=args;
    if(!kind||!words.length)fail('Usage: remember <agent> <kind> <text ...>');
    const result=await writeMemory({agent,kind,text:words.join(' ')});
    console.log(JSON.stringify(result,null,2));return;
  }
  if(command==='history'){
    const [agent,after='0']=args;
    const result=await readHistory({agent,after:Number(after)});
    console.log(JSON.stringify(result,null,2));return;
  }
  if(command==='outbox'){
    console.log(JSON.stringify({outbox:outboxPath(),pending:pendingOutbox()},null,2));return;
  }
  if(command==='flush'){
    console.log(JSON.stringify(await flushOutbox({routes}),null,2));return;
  }
  if(command==='watch'){
    const interval=Math.max(5000,Math.min(300000,Number(process.env.HOSPOSIK_WATCH_INTERVAL_MS||30000)));
    let stopped=false;
    const stop=()=>{stopped=true;};
    process.once('SIGINT',stop);process.once('SIGTERM',stop);
    while(!stopped){
      const probes=await inspectRoutes(routes);
      const flush=await flushOutbox({routes});
      console.log(JSON.stringify({observed_at:new Date().toISOString(),probes,flush}));
      await sleep(interval);
    }
    return;
  }
  fail('Usage: node bin/resilient-agent.mjs {probe|remember|history|outbox|flush|watch}');
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
  main().catch(error=>{console.error(error.message);process.exitCode=1;});
}
