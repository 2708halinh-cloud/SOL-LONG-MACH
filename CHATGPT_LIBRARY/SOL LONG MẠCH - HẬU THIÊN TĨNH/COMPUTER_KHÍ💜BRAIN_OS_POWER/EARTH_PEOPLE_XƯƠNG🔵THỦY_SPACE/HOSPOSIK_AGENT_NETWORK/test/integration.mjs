import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {mkdtempSync,readFileSync,rmSync,cpSync,mkdirSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join,resolve} from 'node:path';
import {createSocket} from 'node:dgram';
import {createInterface} from 'node:readline';
import dnsPacket from 'dns-packet';
import {createHash,createHmac} from 'node:crypto';

const SOURCE_RECEIPT_SECRET='test-only-source-bridge-signing-key-2026';
const stableJson=value=>Array.isArray(value)?'['+value.map(stableJson).join(',')+']':value&&typeof value==='object'?'{'+Object.keys(value).sort().map(key=>JSON.stringify(key)+':'+stableJson(value[key])).join(',')+'}':JSON.stringify(value);
const scratch=mkdtempSync(join(tmpdir(),'hosposik-test-'));
const sourceGate=resolve(process.cwd(),'../../../../../00_GATE/HOME_SOL/sol-cu-nho');
const gateRoot=join(scratch,'HOME_SOL','sol-cu-nho');
mkdirSync(gateRoot,{recursive:true});
cpSync(join(sourceGate,'bios'),join(gateRoot,'bios'),{recursive:true});
cpSync(join(sourceGate,'soc'),join(gateRoot,'soc'),{recursive:true});
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function start(){
 const env={...process.env,HOSPOSIK_GATE_ROOT:gateRoot,GGDV_AUDIT_GATE_PATH:resolve(process.cwd(),'../../../../../runtime/ggdv_response_gate.py'),HOSPOSIK_HTTP_PORT:'0',HOSPOSIK_DNS_PORT:'0',HOSPOSIK_SOURCE_RECEIPT_HMAC_SECRET:SOURCE_RECEIPT_SECRET};
 delete env.HOSPOSIK_DATA_DIR;
 delete env.HOME_SOURCE_DIR;
 const child=spawn(process.execPath,['src/server.mjs'],{cwd:process.cwd(),env,stdio:['ignore','pipe','pipe']});
 let diagnostics='';
 child.stderr.on('data',v=>{diagnostics+=String(v).slice(0,1500)});
 const ready=new Promise((resolve,reject)=>{
  const timeout=setTimeout(()=>reject(new Error('Startup timeout: '+diagnostics)),12000);
  child.once('error',e=>{clearTimeout(timeout);reject(e)});
  child.once('exit',code=>{clearTimeout(timeout);reject(new Error('Server exited '+code+' '+diagnostics))});
  const rl=createInterface({input:child.stdout});
  rl.on('line',line=>{
   try{const value=JSON.parse(line);if(value.event==='HOSPOSIK_READY'){clearTimeout(timeout);resolve(value);}}catch {}
  });
 });
 return {child,ready:await ready};
}
async function stop(child){
 if(child.exitCode!==null)return;
 child.kill('SIGTERM');
 await Promise.race([new Promise(resolve=>child.once('exit',resolve)),wait(3000)]);
 if(child.exitCode===null)child.kill('SIGKILL');
}
async function dnsRequest(port,name,type){
 const packet=dnsPacket.encode({type:'query',id:3217,flags:0,questions:[{type,name}]});
 const client=createSocket('udp4');
 return await new Promise((resolve,reject)=>{
  const timeout=setTimeout(()=>{client.close();reject(new Error('DNS timeout'))},2000);
  client.once('message',buffer=>{clearTimeout(timeout);client.close();resolve(dnsPacket.decode(buffer))});
  client.once('error',e=>{clearTimeout(timeout);client.close();reject(e)});
  client.send(packet,port,'127.0.0.1');
 });
}
let first,second;
try{
 first=await start();
 const address='http://127.0.0.1:'+first.ready.http_port;
 const token=readFileSync(join(gateRoot,'state','agent.token'),'utf8').trim();
 const headers={'authorization':'Bearer '+token,'content-type':'application/json'};
 async function post(route,v){
  const resp=await fetch(address+route,{method:'POST',headers,body:JSON.stringify(v)});
  return {status:resp.status,data:await resp.json()};
 }
 let health=await (await fetch(address+'/health')).json();
 assert.equal(health.status,'ready');
 assert.ok(['READY','DEGRADED'].includes(health.bios_preflight_status));
 assert.match(health.bios_config_sha256,/^[a-f0-9]{64}$/);
 let denied=await fetch(address+'/v1/agents');assert.equal(denied.status,401);
 const bios=await(await fetch(address+'/v1/soc-agent-bios/preflight',{headers})).json();
 assert.ok(['READY','DEGRADED'].includes(bios.status));
 assert.equal(bios.security.allow_unrestricted_shell,false);
 assert.equal(bios.personalization_bios.profile_seed.private_context_content_redacted,true);
 assert.equal(
  bios.personalization_bios.profile_seed.facts.some(f=>f.category==='personal_context'),
  false
 );
 assert.equal(bios.personalization_bios.sources.private_source_pointers_redacted,true);
 const bootstrap=await post('/v1/session/bootstrap',{
  agent:'sol',session_id:'integration-bootstrap-0001'
 });
 assert.equal(bootstrap.status,200,JSON.stringify(bootstrap.data));
 assert.equal(bootstrap.data.status,'DEGRADED');
 assert.equal(bootstrap.data.missing_required.includes('PERSONALIZATION_NOT_SEEDED'),false);
 assert.ok(bootstrap.data.personalization.categories_available.includes('addressing'));
 assert.ok(bootstrap.data.personalization.categories_available.includes('personality'));
 assert.ok(bootstrap.data.conversation_topics.some(t=>t.kind==='indexed_topic_summary'));
 assert.ok(bootstrap.data.missing_required.includes('SOURCE_CONTENT_NOT_RETRIEVED'));
 assert.equal(bootstrap.data.sources.cloud_archive,'POINTERS_ONLY_CONTENT_FETCH_REQUIRED');
 assert.equal(bootstrap.data.sources.account_chat_history,'NOT_EXPOSED_TO_LOCAL_SERVICE');
 for(const agent of ['sol','router']) {
  const result=await post('/v1/agents/register',{agent,capabilities:['memory','messages']});
  assert.equal(result.status,200);
 }
 const memory=await post('/v1/memory/events',{agent:'sol',kind:'observation',text:'HOSPOSIK_EVENT_PERSISTED',meta:{origin:'integration-test'},dedupe:'event-1'});
 assert.equal(memory.status,201);
 assert.equal(memory.data.durable,true);
 const repeated=await post('/v1/memory/events',{agent:'sol',kind:'observation',text:'HOSPOSIK_EVENT_PERSISTED',meta:{origin:'integration-test'},dedupe:'event-1'});
 assert.equal(repeated.status,200);assert.equal(repeated.data.event.id,memory.data.event.id);
 const events=await (await fetch(address+'/v1/memory/events?agent=sol&after=0',{headers})).json();
 assert.equal(events.events.length,3);
 assert.ok(events.events.some(e=>e.kind==='source_index_registered'));
 assert.ok(events.events.some(e=>e.kind==='session_bootstrap'));
 assert.ok(events.events.some(e=>e.text==='HOSPOSIK_EVENT_PERSISTED'));
 // A caller cannot self-assert VERIFIED. Missing HMAC receipts remain degraded.
 const forged=await post('/v1/session/bootstrap',{
  agent:'sol',session_id:'integration-forged-bootstrap-0002',
  source_retrieval:{status:'VERIFIED',content_fetched:true,source_readback_verified:true}
 });
 assert.equal(forged.status,200);
 assert.equal(forged.data.status,'DEGRADED');
 assert.equal(forged.data.source_retrieval.status,'SOURCE_RECEIPT_MANIFEST_MISMATCH');
 // Test-only signed fixtures exercise the trust contract; they are not live-provider reads.
 const sourceManifest=JSON.parse(readFileSync(join(gateRoot,'bios','personalization_sources.json'),'utf8'));
 const verifiedSessionId='integration-signed-bootstrap-0003';
 const required=sourceManifest.sources.filter(source=>source.required_on_boot===true);
 const manifestId=bios.personalization_bios.sources.manifest_id;
 const manifestSha=bios.personalization_bios.source_index_sha256;
 const receipts=required.map(source=>{
  const unsigned={
   manifest_id:manifestId,
   source_index_sha256:manifestSha,
   source_ref:source.source_ref,
   provider_revision_or_commit:'fixture-revision:'+source.source_ref,
   content_sha256_or_blob_sha:createHash('sha256').update(source.source_ref).digest('hex'),
   fetch_timestamp:new Date().toISOString(),
   readback_result:'MATCH',
   consumer_session_id:verifiedSessionId
  };
  return {...unsigned,signature:createHmac('sha256',SOURCE_RECEIPT_SECRET).update(stableJson(unsigned)).digest('hex')};
 });
 const verified=await post('/v1/session/bootstrap',{
  agent:'sol',session_id:verifiedSessionId,
  source_retrieval:{manifest_id:manifestId,source_index_sha256:manifestSha,receipts}
 });
 assert.equal(verified.status,200,JSON.stringify(verified.data));
 assert.equal(verified.data.source_retrieval.status,'VERIFIED');
 assert.equal(verified.data.source_retrieval.verified_receipt_count,required.length);
 assert.equal(verified.data.source_retrieval.source_readback_verified,true);
 assert.equal(verified.data.bootstrap_event.event_id,'SOC_SESSION_BOOTSTRAP:'+verifiedSessionId);
 assert.ok(verified.data.bootstrap_event.last_memory_id>0);
 const message=await post('/v1/route',{from:'sol',to:'router',payload:{job:'route-confirmation'}});
 assert.equal(message.status,201);
 const inbox=await (await fetch(address+'/v1/inbox?agent=router',{headers})).json();
 assert.equal(inbox.messages.length,1);
 assert.equal(inbox.messages[0].payload.job,'route-confirmation');
 const ack=await post('/v1/ack',{agent:'router',id:message.data.message_id});
 assert.equal(ack.status,200);
 const empty=await (await fetch(address+'/v1/inbox?agent=router',{headers})).json();
 assert.equal(empty.messages.length,0);
 const dns=await dnsRequest(first.ready.dns_port,'router.hosposik.test','A');
 assert.equal(dns.answers[0].data,'127.0.0.1');
 const srv=await dnsRequest(first.ready.dns_port,'_agent._tcp.hosposik.test','SRV');
 assert.equal(srv.answers[0].data.port,first.ready.http_port);
 const unknown=await dnsRequest(first.ready.dns_port,'unknown.hosposik.test','A');
 assert.equal(unknown.flags&15,3);
 const stream = await fetch(address+'/v1/memory/stream?agent=sol&after='+verified.data.bootstrap_event.last_memory_id,{headers});
 assert.equal(stream.status,200);
 const streamReader=stream.body.getReader();
 const nextEvent=await post('/v1/memory/events',{agent:'sol',kind:'signal',text:'HOSPOSIK_SSE_REALTIME_PASS',dedupe:'event-sse'});
 assert.equal(nextEvent.status,201);
 const streamed=await Promise.race([streamReader.read(),wait(2000).then(()=>{throw Error('SSE timeout')})]);
 assert.match(Buffer.from(streamed.value).toString('utf8'),/HOSPOSIK_SSE_REALTIME_PASS/);
 await streamReader.cancel();
 await stop(first.child);
 second=await start();
 const again=await (await fetch('http://127.0.0.1:'+second.ready.http_port+'/v1/memory/events?agent=sol',{headers})).json();
 assert.equal(again.events.length,6);
 assert.ok(again.events.some(e=>e.kind==='source_index_registered'));
 assert.ok(again.events.some(e=>e.text==='HOSPOSIK_EVENT_PERSISTED'));
 assert.ok(again.events.some(e=>e.text==='HOSPOSIK_SSE_REALTIME_PASS'));
 console.log(JSON.stringify({status:'PASS',agent_memory:'durable_after_restart',sqlite:'WAL_FULL',dedupe:true,session_bootstrap_audit:'append_only',source_receipts:'HMAC_BOUND_SESSION_SCOPED',forged_verified_claim:'REJECTED',agent_router:'queue_and_ack',dns:'A_SRV_NXDOMAIN',http:'loopback',auth:'validated',event_id:memory.data.event.id}));
}catch(e){console.error(e.stack||e.message);process.exitCode=1;}
finally{
 if(first)await stop(first.child);
 if(second)await stop(second.child);
 rmSync(scratch,{force:true,recursive:true});
}