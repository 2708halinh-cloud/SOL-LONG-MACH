#!/usr/bin/env node
import {readFileSync} from 'node:fs';
import {spawnSync} from 'node:child_process';
import {randomUUID} from 'node:crypto';
import {resolve,dirname,join} from 'node:path';
import {fileURLToPath} from 'node:url';

const dir=resolve(dirname(fileURLToPath(import.meta.url)),'..');
const defaultGateRoot=resolve(dir,'../../../../../00_GATE/HOME_SOL/sol-cu-nho');
const gateRoot=process.env.HOSPOSIK_GATE_ROOT
 ? resolve(process.env.HOSPOSIK_GATE_ROOT)
 : process.env.HOME_SOURCE_DIR
  ? resolve(process.env.HOME_SOURCE_DIR,'00_GATE','HOME_SOL','sol-cu-nho')
  : defaultGateRoot;
if (!process.env.HOSPOSIK_GATE_ROOT && !process.env.HOME_SOURCE_DIR && process.env.HOSPOSIK_ALLOW_REPO_GATE !== '1')
 throw new Error('HOME_SOURCE_DIR_OR_HOSPOSIK_GATE_ROOT_REQUIRED');
const pythonExecutable=process.env.PYTHON_EXECUTABLE||(process.platform==='win32'?'python':'python3');
function runPreflight(){
 const result=spawnSync(pythonExecutable,[join(gateRoot,'soc','bootloader.py'),'--mode','preflight','--root',gateRoot],{
  cwd:gateRoot,encoding:'utf8',windowsHide:true,timeout:20000
 });
 if(result.error)throw new Error('BOOTLOADER_PROCESS_ERROR:'+result.error.message);
 const receipt=JSON.parse(String(result.stdout||'').trim());
 if(result.status!==0||receipt.binary_result!==1)process.exitCode=2;
 return receipt;
}
const address=process.env.HOSPOSIK_URL||'http://127.0.0.1:8788';
const u=new URL(address);
if(u.protocol!=='http:'||u.hostname!=='127.0.0.1')throw Error('Client only supports the local loopback HOSPOSIK runtime');
const [command,...args]=process.argv.slice(2);
const headers={'content-type':'application/json'};
if(!['health','preflight'].includes(command)){
 const path=process.env.HOSPOSIK_TOKEN_FILE||join(gateRoot,'state','agent.token');
 headers.authorization='Bearer '+readFileSync(path,'utf8').trim();
}
async function request(path,body){
 const result=await fetch(address+path,{
  method:body===undefined?'GET':'POST',
  headers,
  ...(body===undefined?{}:{body:JSON.stringify(body)}),
  signal:AbortSignal.timeout(10000)
 });
 const reply=await result.json();
 if(!result.ok)throw Error(result.status+': '+(reply.error||'request failed'));
 return reply;
}
function checkAgent(id){
 if(typeof id!=='string'||!/^[a-z][a-z0-9_-]{1,62}$/.test(id))throw Error('Invalid agent name');
 return id;
}
async function register(agent){
 return request('/v1/agents/register',{agent:checkAgent(agent),capabilities:['memory','messages','routing']});
}
async function main(){
 switch(command){
  case 'health':
   return request('/health');
  case 'preflight':
   return runPreflight();
  case 'bootstrap': {
   const agent=checkAgent(args[0]||'sol');
   const sessionId=args.find(v=>v.startsWith('--session='))?.slice(10)||randomUUID();
   return request('/v1/session/bootstrap',{
    agent,
    session_id:sessionId,
    include_private:args.includes('--include-private')
   });
  }
  case 'profile':
   return request('/v1/outer-brain/profile?agent='+encodeURIComponent(checkAgent(args[0]||'sol'))+
    (args.includes('--include-private')?'&include_private=true':''));
  case 'profile-add': {
   const raw=args.join(' ');
   if(!raw)throw Error('Usage: profile-add <JSON fact>');
   return request('/v1/outer-brain/profile',JSON.parse(raw));
  }
  case 'location-set': {
   const raw=args.join(' ');
   if(!raw)throw Error('Usage: location-set <JSON location with consent:true>');
   return request('/v1/outer-brain/location',JSON.parse(raw));
  }
  case 'watch-root': {
   const raw=args.join(' ');
   if(!raw)throw Error('Usage: watch-root <JSON config with consent:true and metadata_only>');
   return request('/v1/outer-brain/watch-roots',JSON.parse(raw));
  }
  case 'maintenance':
   return request('/v1/outer-brain/maintenance',{mode:args[0]||'check'});
  case 'register':
   return register(args[0]);
  case 'agents':
   return request('/v1/agents');
  case 'remember': {
   const [agent,kind,...words]=args;
   if(!kind||words.length===0)throw Error('Usage: remember <agent> <kind> <text ...>');
   await register(agent);
   const data=await request('/v1/memory/events',{agent,kind,text:words.join(' ')});
   return {durable:data.durable,id:data.event.id,agent,kind:data.event.kind,created_at:data.event.created_at};
  }
  case 'history': {
   const [agent,after='0']=args;
   checkAgent(agent);
   return request('/v1/memory/events?agent='+encodeURIComponent(agent)+'&after='+Number(after));
  }
  case 'send': {
   const [from,to,...json]=args;
   checkAgent(to);await register(from);
   if(!json.length)throw Error('Usage: send <from> <to> <JSON payload>');
   return request('/v1/route',{from,to,payload:JSON.parse(json.join(' '))});
  }
  case 'inbox': {
   const agent=checkAgent(args[0]);
   return request('/v1/inbox?agent='+encodeURIComponent(agent));
  }
  case 'ack': {
   const [agent,id]=args;
   checkAgent(agent);
   return request('/v1/ack',{agent,id:Number(id)});
  }
  default: throw Error('Usage: node bin/agent.mjs {health|preflight|bootstrap|profile|profile-add|location-set|watch-root|maintenance|register|agents|remember|history|send|inbox|ack} ...');
 }
}
main().then(value=>{
 console.log(JSON.stringify(value,null,2));
 if(command==='preflight' && value?.status==='BLOCKED') process.exitCode=2;
}).catch(err=>{console.error(err.message);process.exitCode=1;});