import assert from 'node:assert/strict';
import {mkdtempSync,readFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {buildRoutes,writeMemory,readHistory,pendingOutbox,flushOutbox} from '../bin/resilient-agent.mjs';

const home=mkdtempSync(join(tmpdir(),'hosposik-failover-'));
const env={
  HOSPOSIK_LOCAL_URL:'http://local.invalid:8788',
  HOSPOSIK_CLOUDFLARE_URL:'https://primary.invalid',
  HOSPOSIK_BACKUP_1_URL:'https://backup.invalid',
  HOSPOSIK_LOCAL_TOKEN:'local-token-for-tests-000000000000000000000000',
  HOSPOSIK_CLOUDFLARE_TOKEN:'cloud-token-for-tests-00000000000000000000000',
  HOSPOSIK_BACKUP_1_TOKEN:'backup-token-for-tests-0000000000000000000000',
  HOSPOSIK_OUTBOX_FILE:join(home,'outbox.jsonl')
};
const routes=buildRoutes(env);
const ok=(status,data)=>({status,ok:status>=200&&status<300,data,raw:JSON.stringify(data)});
const seen=[];
try{
  // Primary fails before any write. Client selects backup route.
  const failover=await writeMemory({
    agent:'sol',kind:'observation',text:'route failover fixture',
    eventId:'fixture-event-failover-001',routes,env,
    fetcher:async(route,path,options={})=>{
      seen.push({route:route.id,path,method:options.method||'GET'});
      if(route.id==='local')throw Object.assign(new Error('dns unavailable'),{cause:{code:'ENOTFOUND'}});
      if(path==='/health')return ok(200,{status:'ready'});
      if(path==='/v1/agents/register')return ok(200,{registered:'sol'});
      if(path==='/v1/memory/events'&&options.method==='POST')return ok(201,{durable:true,event:{id:71}});
      throw new Error('Unexpected route request '+route.id+' '+path);
    }
  });
  assert.equal(failover.status,'DELIVERED_AND_RECORDED');
  assert.equal(failover.route_id,'cloudflare_primary');
  assert.equal(failover.server_event_id,71);
  assert.equal(seen.some(x=>x.route==='local'&&x.path==='/v1/memory/events'),false);
  assert.equal(pendingOutbox(env).length,0);

  // Once the memory POST is attempted, ambiguity must never trigger a second
  // independent route write. The outbox keeps a DELIVERY_UNKNOWN receipt.
  const before=seen.length;
  const unknown=await writeMemory({
    agent:'sol',kind:'observation',text:'ambiguous delivery fixture',
    eventId:'fixture-event-ambiguous-002',routes,env,
    fetcher:async(route,path,options={})=>{
      seen.push({route:route.id,path,method:options.method||'GET'});
      if(path==='/health')return ok(200,{status:'ready'});
      if(path==='/v1/agents/register')return ok(200,{registered:'sol'});
      if(path==='/v1/memory/events'&&options.method==='POST')
        throw Object.assign(new Error('connection reset after request write'),{cause:{code:'ECONNRESET'}});
      throw new Error('Unexpected route request '+route.id+' '+path);
    }
  });
  assert.equal(unknown.status,'DELIVERY_UNKNOWN');
  const afterUnknown=seen.slice(before);
  assert.equal(afterUnknown.some(x=>x.route==='backup_1'),false);
  const journal=readFileSync(env.HOSPOSIK_OUTBOX_FILE,'utf8');
  assert.match(journal,/DELIVERY_UNKNOWN/);
  assert.equal(pendingOutbox(env).some(x=>x.event_id==='fixture-event-ambiguous-002'),false);

  // When every health check fails before any POST, keep a durable pending event.
  const offline=await writeMemory({
    agent:'sol',kind:'observation',text:'offline queue fixture',
    eventId:'fixture-event-offline-003',routes,env,
    fetcher:async(route,path)=>{
      if(path==='/health')throw Object.assign(new Error('network unavailable'),{cause:{code:'ENETUNREACH'}});
      throw new Error('A POST must not occur while all routes are unhealthy');
    }
  });
  assert.equal(offline.status,'QUEUED_OFFLINE_OR_UNAUTHORIZED');
  assert.equal(pendingOutbox(env).some(x=>x.event_id==='fixture-event-offline-003'),true);

  // The same event ID is replayed after a pre-write outage; it is not
  // regenerated, and the route server deduplicates by this stable key.
  const flushed=await flushOutbox({
    routes,env,
    fetcher:async(route,path,options={})=>{
      if(path==='/health')return ok(200,{status:'ready'});
      if(path==='/v1/agents/register')return ok(200,{registered:'sol'});
      if(path==='/v1/memory/events'&&options.method==='POST')
        return ok(201,{durable:true,event:{id:88}});
      throw new Error('Unexpected flush request '+path);
    }
  });
  assert.equal(flushed.delivered,1);
  assert.equal(flushed.remaining,0);
  assert.equal(flushed.receipts[0].event_id,'fixture-event-offline-003');

  // Read-only history may safely fall through to the next route.
  const history=await readHistory({
    agent:'sol',after:0,routes,env,
    fetcher:async(route,path)=>{
      if(route.id==='local')throw Object.assign(new Error('primary unavailable'),{cause:{code:'ECONNREFUSED'}});
      if(path==='/health')return ok(200,{status:'ready'});
      if(path.startsWith('/v1/memory/events'))return ok(200,{events:[{id:12,text:'backup read'}]});
      throw new Error('Unexpected read route');
    }
  });
  assert.equal(history.status,'READBACK');
  assert.equal(history.route_id,'cloudflare_primary');
  assert.equal(history.events[0].text,'backup read');

  await assert.rejects(
    writeMemory({agent:'sol',kind:'bad',text:'secret test',meta:{access_token:'do-not-store'},eventId:'fixture-secret-004',routes,env}),
    /Sensitive field refused/
  );
  console.log(JSON.stringify({
    status:'PASS',
    prewrite_route_failover:true,
    ambiguous_write_stops_failover:true,
    durable_offline_outbox:true,
    readonly_history_failover:true,
    sensitive_payload_rejected:true
  }));
}finally{
  rmSync(home,{recursive:true,force:true});
}
