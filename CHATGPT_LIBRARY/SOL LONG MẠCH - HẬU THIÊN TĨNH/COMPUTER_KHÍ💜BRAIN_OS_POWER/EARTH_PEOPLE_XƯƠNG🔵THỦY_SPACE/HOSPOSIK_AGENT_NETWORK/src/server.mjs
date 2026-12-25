import {DatabaseSync} from 'node:sqlite';
import {createServer} from 'node:http';
import {createSocket} from 'node:dgram';
import {readFileSync, writeFileSync, mkdirSync, existsSync, chmodSync, lstatSync} from 'node:fs';
import {join, resolve, dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHmac, randomBytes, randomUUID, timingSafeEqual} from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {hostname} from 'node:os';
import dnsPacket from 'dns-packet';
import {createOuterBrain} from './outer-brain.mjs';

const runtimeRoot = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const defaultGateRoot = resolve(runtimeRoot, '../../../../../00_GATE/HOME_SOL/sol-cu-nho');
const gateRoot = process.env.HOSPOSIK_GATE_ROOT
 ? resolve(process.env.HOSPOSIK_GATE_ROOT)
 : process.env.HOME_SOURCE_DIR
  ? resolve(process.env.HOME_SOURCE_DIR, '00_GATE', 'HOME_SOL', 'sol-cu-nho')
  : defaultGateRoot;
if (!process.env.HOSPOSIK_GATE_ROOT && !process.env.HOME_SOURCE_DIR && process.env.HOSPOSIK_ALLOW_REPO_GATE !== '1')
 throw new Error('HOME_SOURCE_DIR_OR_HOSPOSIK_GATE_ROOT_REQUIRED');
const instanceId = process.env.HOSPOSIK_INSTANCE_ID || randomUUID();
const pythonExecutable = process.env.PYTHON_EXECUTABLE || (process.platform === 'win32' ? 'python' : 'python3');
function runBootloader(mode, sessionId) {
 const args = [join(gateRoot,'soc','bootloader.py'),'--mode',mode,'--root',gateRoot,'--pid',String(process.pid),'--instance-id',instanceId];
 if (sessionId) args.push('--session-id',sessionId);
 const result = spawnSync(pythonExecutable,args,{
  cwd:gateRoot,encoding:'utf8',windowsHide:true,timeout:20000,maxBuffer:2*1024*1024
 });
 if (result.error) throw new Error('BOOTLOADER_PROCESS_ERROR:'+result.error.message);
 let receipt;
 try { receipt = JSON.parse(String(result.stdout||'').trim()); }
 catch { throw new Error('BOOTLOADER_INVALID_JSON_EXIT_'+result.status+':'+String(result.stderr||result.stdout||'').slice(0,1200)); }
 if (result.status !== 0 || receipt.binary_result !== 1)
  throw new Error('BOOTLOADER_BLOCKED:'+String(receipt.raw_error||receipt.status||result.status)+':'+JSON.stringify(receipt).slice(0,2500));
 return receipt;
}
function releaseBootloaderLease() {
 const args = [join(gateRoot,'soc','bootloader.py'),'--mode','release','--root',gateRoot,'--pid',String(process.pid),'--instance-id',instanceId];
 const result = spawnSync(pythonExecutable,args,{cwd:gateRoot,encoding:'utf8',windowsHide:true,timeout:10000});
 return {status:result.status,stdout:String(result.stdout||'').trim(),stderr:String(result.stderr||'').trim()};
}
const biosPreflight = runBootloader('startup');
function isSocToolAllowed(toolName) {
 return Array.isArray(biosPreflight.security?.allowed_tools) &&
  biosPreflight.security.allowed_tools.includes(toolName);
}
function requireSocTool(toolName, res) {
 if (isSocToolAllowed(toolName)) return true;
 send(res,403,{error:'SOC_TOOL_NOT_ALLOWED_BY_READ_ONLY_BIOS',tool:toolName,preflight_status:biosPreflight.status});
 return false;
}
const publicMode = process.env.HOSPOSIK_PUBLIC_MODE === 'true';
if (publicMode && !process.env.HOSPOSIK_TOKEN) throw Error('HOSPOSIK_TOKEN must be set in public mode');
const host = publicMode ? '0.0.0.0' : '127.0.0.1';
const httpPort = Number((publicMode ? process.env.PORT : undefined) ?? process.env.HOSPOSIK_HTTP_PORT ?? '8788');
const dnsPort = Number(process.env.HOSPOSIK_DNS_PORT ?? '15353');
const base = resolve(biosPreflight.resolved_paths.state_dir);
if (process.env.HOSPOSIK_DATA_DIR && resolve(process.env.HOSPOSIK_DATA_DIR) !== base)
 throw Error('MULTIPLE_STATE_ROOTS_DISABLED: use the 00_GATE state directory only');
mkdirSync(base, {recursive:true, mode:0o700});
function assertCurrentWriterLease(){
 const leasePath=join(base,'lease.json');
 const stat=lstatSync(leasePath);
 if(!stat.isFile()||stat.isSymbolicLink())throw new Error('SINGLE_WRITER_LEASE_NOT_REGULAR');
 const lease=JSON.parse(readFileSync(leasePath,'utf8'));
 if(Number(lease.pid)!==process.pid||lease.instance_id!==instanceId||lease.host===undefined)
  throw new Error('SINGLE_WRITER_OWNER_MISMATCH');
 const expiry=Date.parse(lease.expires_at||'');
 if(!Number.isFinite(expiry)||expiry<=Date.now())
  throw new Error('SINGLE_WRITER_LEASE_EXPIRED');
 return lease;
}
const tokenPath = resolve(process.env.HOSPOSIK_TOKEN_FILE ?? join(base,'agent.token'));
if (!publicMode && !existsSync(tokenPath)) writeFileSync(tokenPath,randomBytes(32).toString('hex')+'\n',{mode:0o600,flag:'wx'});
if (!publicMode) { try {chmodSync(tokenPath,0o600);}catch {} }
const token = (publicMode ? process.env.HOSPOSIK_TOKEN : readFileSync(tokenPath,'utf8')).trim();
if (token.length<32) throw Error('A token with at least 32 characters is required');
assertCurrentWriterLease();
const db = new DatabaseSync(join(base,'memory.sqlite'));
db.exec('PRAGMA journal_mode = WAL; PRAGMA synchronous = FULL; PRAGMA busy_timeout = 5000;');
db.exec(
 'CREATE TABLE IF NOT EXISTS memory (id INTEGER PRIMARY KEY AUTOINCREMENT, agent TEXT NOT NULL, kind TEXT NOT NULL, text TEXT NOT NULL, meta TEXT NOT NULL, created_at TEXT NOT NULL, dedupe TEXT, UNIQUE(agent,dedupe));'+
 'CREATE TABLE IF NOT EXISTS agents (agent TEXT PRIMARY KEY, capabilities TEXT NOT NULL, last_seen TEXT NOT NULL);'+
 'CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY AUTOINCREMENT, source TEXT NOT NULL, destination TEXT NOT NULL, payload TEXT NOT NULL, created_at TEXT NOT NULL, ack_at TEXT);'
);
const listAgents = db.prepare('SELECT agent,capabilities,last_seen FROM agents ORDER BY agent LIMIT 200');
const addAgent = db.prepare('INSERT INTO agents(agent,capabilities,last_seen) VALUES (?,?,?) ON CONFLICT(agent) DO UPDATE SET capabilities=excluded.capabilities,last_seen=excluded.last_seen');
const findAgent = db.prepare('SELECT agent FROM agents WHERE agent=?');
const addMemory = db.prepare('INSERT OR IGNORE INTO memory(agent,kind,text,meta,created_at,dedupe) VALUES (?,?,?,?,?,?)');
const findMemoryDedupe = db.prepare('SELECT * FROM memory WHERE agent=? AND dedupe=?');
const findMemory = db.prepare('SELECT * FROM memory WHERE id=?');
const recentMemory = db.prepare('SELECT * FROM memory WHERE id>? AND agent=? ORDER BY id LIMIT 100');
const addMessage = db.prepare('INSERT INTO messages(source,destination,payload,created_at) VALUES (?,?,?,?)');
const findMessages = db.prepare('SELECT * FROM messages WHERE destination=? AND id>? AND ack_at IS NULL ORDER BY id LIMIT 100');
const ackMessage = db.prepare('UPDATE messages SET ack_at=? WHERE id=? AND destination=? AND ack_at IS NULL');
const maxMemory = db.prepare('SELECT COALESCE(MAX(id),0) AS last_id FROM memory');
const eventStreams = new Set();
const JSON_HEADERS={'content-type':'application/json; charset=utf-8','cache-control':'no-store','x-content-type-options':'nosniff'};
function send(res,status,object){if(res.writableEnded)return;res.writeHead(status,JSON_HEADERS);res.end(JSON.stringify(object));}
function authorize(req){
 const sent=req.headers.authorization?.replace(/^Bearer /i,'')??'';
 const a=Buffer.from(sent),b=Buffer.from(token);
 return a.length===b.length && timingSafeEqual(a,b);
}
function validAgent(value){return typeof value==='string' && /^[a-z][a-z0-9_-]{1,62}$/.test(value);}
function stableJson(value){
 if(Array.isArray(value))return '['+value.map(stableJson).join(',')+']';
 if(value&&typeof value==='object')
  return '{'+Object.keys(value).sort().map(key=>JSON.stringify(key)+':'+stableJson(value[key])).join(',')+'}';
 return JSON.stringify(value);
}
function trimEvent(e){
 const envelope=JSON.parse(e.meta);
 const wrapped=envelope&&typeof envelope==='object'&&typeof envelope.event_id==='string';
 return {
  id:e.id,agent:e.agent,kind:wrapped?(envelope.kind||e.kind):e.kind,
  text:wrapped?(envelope.text||e.text):e.text,
  meta:wrapped?(envelope.meta||{}):envelope,
  event_id:wrapped?envelope.event_id:(e.dedupe||null),
  created_at:wrapped?(envelope.created_at||e.created_at):e.created_at
 };
}
async function bodyJson(req){
 const chunks=[];let length=0;
 for await (const part of req) {length+=part.length;if(length>128*1024)throw Error('body_exceeds_128KiB');chunks.push(part);}
 const object=JSON.parse(Buffer.concat(chunks).toString('utf8'));
 if(!object||typeof object!=='object'||Array.isArray(object))throw Error('object_required');
 return object;
}
function runSpool(event){
 const args=[join(gateRoot,'soc','spool_sink.py'),'--mode','append-flush',
  '--spool-path',join(base,'spool','pending.jsonl'),
  '--db-path',join(base,'memory.sqlite'),
  '--agent',String(event.agent),
  '--busy-timeout-ms','5000',
  '--writer-lease',join(base,'lease.json'),
  '--owner-pid',String(process.pid),
  '--instance-id',instanceId];
 const child=spawnSync(pythonExecutable,args,{
  cwd:gateRoot,encoding:'utf8',input:JSON.stringify(event),
  windowsHide:true,timeout:20000,maxBuffer:2*1024*1024
 });
 if(child.error)throw new Error('SPOOL_PROCESS_ERROR:'+child.error.message);
 let receipt;
 try{receipt=JSON.parse(String(child.stdout||'').trim());}
 catch{throw new Error('SPOOL_INVALID_JSON_EXIT_'+child.status+':'+String(child.stderr||child.stdout||'').slice(0,1200));}
 if(child.status!==0)throw new Error('SPOOL_COMMIT_NOT_VERIFIED:'+JSON.stringify(receipt).slice(0,1600));
 const snapshot=runBootloader('checkpoint');
 const eventCursor=snapshot.last_good_snapshot?.payload?.event_cursor;
 if(!eventCursor || !Number.isInteger(eventCursor.last_memory_id))
  throw new Error('LAST_GOOD_EVENT_CURSOR_READBACK_MISSING');
 receipt.last_good_snapshot_sha256=snapshot.last_good_snapshot?.sha256 || null;
 receipt.last_memory_id=eventCursor.last_memory_id;
 receipt.last_event_id=eventCursor.last_event_id || null;
 return receipt;
}
function runAuditGate(mode,payload){
 const child=spawnSync(pythonExecutable,[
  join(gateRoot,'soc','audit_gate.py'),'--mode',mode
 ],{
  cwd:gateRoot,encoding:'utf8',input:JSON.stringify(payload),
  windowsHide:true,timeout:12000,maxBuffer:512*1024
 });
 if(child.error)throw new Error('AUDIT_GATE_PROCESS_ERROR:'+child.error.message);
 let decision;
 try{decision=JSON.parse(String(child.stdout||'').trim());}
 catch{throw new Error('AUDIT_GATE_INVALID_JSON_EXIT_'+child.status+':'+String(child.stderr||child.stdout||'').slice(0,1200));}
 return decision;
}
function persistAndStream(event){
 const receipt=runSpool(event);
 const eventId=event.event_id;
 const row=findMemoryDedupe.get(event.agent,eventId);
 if(!row)throw new Error('SPOOL_DB_EXACT_READBACK_MISSING:'+eventId);
 const readback=trimEvent(row);
 if(readback.event_id!==eventId)throw new Error('SPOOL_DB_EVENT_ID_MISMATCH:'+eventId);
 if(receipt.append?.status!=='ALREADY_COMMITTED'&&Number(receipt.flush?.committed||0)>0)streamEvent(readback);
 if(Number(receipt.last_memory_id||0)<Number(row.id))
  throw new Error('LAST_GOOD_MEMORY_CURSOR_BEHIND_WATCH_EVENT');
 return readback;
}
function streamEvent(event){
 for(const stream of eventStreams) {
  if(stream.agent===event.agent && event.id>stream.after){
   try{stream.res.write('id: '+event.id+'\nevent: memory\ndata: '+JSON.stringify(event)+'\n\n');stream.after=event.id;}catch {}
  }
 }
}
const outerBrain = createOuterBrain({
 db, timeZone: process.env.HOSPOSIK_TIME_ZONE || 'Asia/Ho_Chi_Minh',
 emit: persistAndStream, touch: () => {},
 checkpoint: () => runBootloader('checkpoint'),
 assertWriterLease: assertCurrentWriterLease,
 canCompact: () => eventStreams.size === 0
});
const stopOuterBrain = outerBrain.start();

// Seed one canonical, append-only profile from verified BIOS pointers. Dedupe hashes
// prevent repeated session starts from creating duplicate facts.
const profileSeed=JSON.parse(readFileSync(join(gateRoot,'bios','personalization_profile.json'),'utf8'));
const profileSeedReceipts=profileSeed.facts.map(fact=>outerBrain.addProfileFact(fact));
const sourceIndex=biosPreflight.personalization_bios.sources;
const sourceEntries=Array.isArray(sourceIndex?.sources)?sourceIndex.sources:[];
if(!sourceEntries.length || sourceEntries.some(source=>!source || typeof source.source_ref!=='string' || !source.source_ref.trim()) || new Set(sourceEntries.map(source=>source.source_ref)).size!==sourceEntries.length)throw new Error('PERSONALIZATION_SOURCE_INDEX_INVALID');
const requiredSourceRefs=sourceEntries.filter(source=>source.required_on_boot===true);
const sourceIndexSha256=biosPreflight.personalization_bios.source_index_sha256;
const sourceIndexRegisteredAt=sourceIndex.registered_at_utc;
if(!/^[a-f0-9]{64}$/.test(sourceIndexSha256) || typeof sourceIndexRegisteredAt!=='string' || !Number.isFinite(Date.parse(sourceIndexRegisteredAt)))
 throw new Error('PERSONALIZATION_SOURCE_INDEX_IDENTITY_INVALID');
const sourceIndexEvent={
 event_id:'HOME_SOURCE_SOURCE_INDEX_REGISTERED:'+sourceIndexSha256,
 agent:'sol',
 kind:'source_index_registered',
 text:'Registered source pointers only. No linked source content is imported or represented as fetched by this event.',
 meta:{
  manifest_id:sourceIndex.manifest_id,
  source_index_version:sourceIndex.schema_version,
  source_index_sha256:sourceIndexSha256,
  registered_at_utc:sourceIndexRegisteredAt,
  conversation_count:232,
  source_count:sourceEntries.length,
  required_source_refs:requiredSourceRefs.map(source=>source.source_ref),
  all_source_refs:sourceEntries.map(source=>source.source_ref),
  source_content_fetched:false,
  source_readback_verified:false,
  source_bodies_copied:false,
  retrieval_status:'POINTERS_REGISTERED_CONTENT_FETCH_AND_PROVIDER_READBACK_REQUIRED',
  raw_history_policy:'TARGETED_QUERY_OR_CONVERSATION_ID',
  append_only_supersedes_no_prior_event:false
 },
 created_at:sourceIndexRegisteredAt
};
const sourceIndexReceipt=runSpool(sourceIndexEvent);

// A pointer registration is not a content fetch. Only a host bridge that can
// prove provider readback may satisfy required source retrieval for a session.
// Each receipt is HMAC-bound to this manifest, source and exact consumer session.
function verifySourceRetrieval(received, sessionId) {
 const requiredRefs=requiredSourceRefs.map(source=>source.source_ref);
 const base={
  status:'POINTERS_ONLY_CONTENT_FETCH_REQUIRED',
  required_source_count:requiredRefs.length,
  required_source_refs:requiredRefs,
  verified_receipt_count:0,
  content_fetched:false,
  source_readback_verified:false,
  local_account_history_api:false
 };
 if(!received || typeof received!=='object' || Array.isArray(received))
  return {...base,reason:'HOST_SOURCE_BRIDGE_RECEIPTS_NOT_SUPPLIED'};
 if(received.manifest_id!==sourceIndex.manifest_id ||
    received.source_index_sha256!==sourceIndexSha256 ||
    !Array.isArray(received.receipts))
  return {...base,status:'SOURCE_RECEIPT_MANIFEST_MISMATCH',reason:'MANIFEST_ID_HASH_OR_RECEIPT_LIST_MISMATCH'};
 const secret=process.env.HOSPOSIK_SOURCE_RECEIPT_HMAC_SECRET;
 if(typeof secret!=='string'||secret.length<32)
  return {...base,status:'SOURCE_RECEIPT_SIGNING_KEY_NOT_CONFIGURED',reason:'TRUSTED_HOST_BRIDGE_SIGNING_KEY_REQUIRED'};
 const seen=new Set();
 const verified=[];
 for(const item of received.receipts) {
  if(!item || typeof item!=='object' || Array.isArray(item) || seen.has(item.source_ref))
   return {...base,status:'SOURCE_RECEIPT_INVALID',reason:'MALFORMED_OR_DUPLICATE_SOURCE_RECEIPT'};
  seen.add(item.source_ref);
  if(!requiredRefs.includes(item.source_ref) ||
     typeof item.provider_revision_or_commit!=='string' || !item.provider_revision_or_commit.trim() ||
     typeof item.content_sha256_or_blob_sha!=='string' || !/^(?:[a-f0-9]{40}|[a-f0-9]{64})$/i.test(item.content_sha256_or_blob_sha) ||
     typeof item.fetch_timestamp!=='string' || !Number.isFinite(Date.parse(item.fetch_timestamp)) ||
     item.readback_result!=='MATCH' || item.consumer_session_id!==sessionId ||
     typeof item.signature!=='string' || !/^[a-f0-9]{64}$/i.test(item.signature))
   return {...base,status:'SOURCE_RECEIPT_INVALID',reason:'REQUIRED_RECEIPT_FIELD_OR_SESSION_BINDING_INVALID'};
  const signed={
   manifest_id:sourceIndex.manifest_id,
   source_index_sha256:sourceIndexSha256,
   source_ref:item.source_ref,
   provider_revision_or_commit:item.provider_revision_or_commit,
   content_sha256_or_blob_sha:item.content_sha256_or_blob_sha,
   fetch_timestamp:item.fetch_timestamp,
   readback_result:item.readback_result,
   consumer_session_id:item.consumer_session_id
  };
  const expected=createHmac('sha256',secret).update(stableJson(signed)).digest('hex');
  const actual=Buffer.from(item.signature,'hex');
  const wanted=Buffer.from(expected,'hex');
  if(actual.length!==wanted.length || !timingSafeEqual(actual,wanted))
   return {...base,status:'SOURCE_RECEIPT_SIGNATURE_INVALID',reason:'HOST_BRIDGE_RECEIPT_SIGNATURE_MISMATCH'};
  verified.push({
   source_ref:item.source_ref,
   provider_revision_or_commit:item.provider_revision_or_commit,
   content_sha256_or_blob_sha:item.content_sha256_or_blob_sha,
   fetch_timestamp:item.fetch_timestamp,
   readback_result:'MATCH',
   consumer_session_id:item.consumer_session_id
  });
 }
 if(seen.size!==requiredRefs.length || requiredRefs.some(ref=>!seen.has(ref)))
  return {...base,status:'SOURCE_RECEIPT_SET_INCOMPLETE',verified_receipt_count:verified.length,reason:'NOT_ALL_REQUIRED_SOURCE_REFS_HAVE_VERIFIED_RECEIPTS'};
 return {
  ...base,
  status:'VERIFIED',
  verified_receipt_count:verified.length,
  content_fetched:true,
  source_readback_verified:true,
  receipts:verified,
  reason:'ALL_REQUIRED_SOURCE_RECEIPTS_HMAC_VERIFIED_FOR_THIS_SESSION'
 };
}

const http=createServer(async(req,res)=>{
 try {
  const url=new URL(req.url,'http://127.0.0.1');
  outerBrain.touch();
  if(req.method==='GET'&&url.pathname==='/health'){
   return send(res,200,{service:'HOSPOSIK_AGENT_NETWORK',status:'ready',dns_zone:'hosposik.test',memory:'sqlite_wal_full',last_memory_id:publicMode?undefined:maxMemory.get().last_id,local_only:!publicMode,bios_preflight_status:biosPreflight.status,bios_config_sha256:biosPreflight.bios.contract_sha256});
  }
  if(!authorize(req))return send(res,401,{error:'unauthorized'});
  if(req.method==='GET'&&url.pathname==='/v1/soc-agent-bios/preflight') {
   if(!requireSocTool('tool.invoke',res)) return;
   const privateFacts=profileSeed.facts.filter(fact=>fact.sensitivity==='private');
   const publicProfileSeed={
    ...profileSeed,
    facts:profileSeed.facts.filter(fact=>fact.sensitivity!=='private'),
    private_context_present:privateFacts.length>0,
    private_context_fact_count:privateFacts.length,
    private_context_content_redacted:true
   };
   const sourceEnvelope=biosPreflight.personalization_bios.sources;
   const privateSources=sourceEnvelope.sources.filter(source=>source.sensitivity==='PRIVATE_CONTEXT_POINTER');
   const publicSourceEnvelope={
    ...sourceEnvelope,
    sources:sourceEnvelope.sources.filter(source=>source.sensitivity!=='PRIVATE_CONTEXT_POINTER'),
    private_source_count:privateSources.length,
    private_source_pointers_redacted:true
   };
   return send(res,200,{
    ...biosPreflight,
    personalization_bios:{
     ...biosPreflight.personalization_bios,
     sources:publicSourceEnvelope,
     profile_seed:publicProfileSeed
    }
   });
  }
  if(req.method==='GET'&&url.pathname==='/v1/outer-brain/health') {
   if(!requireSocTool('maintenance.check',res)) return;
   return send(res,200,{...outerBrain.health(),bios_preflight:{
    status:biosPreflight.status,config_sha256:biosPreflight.bios.contract_sha256,
    degraded_boot_allowed:biosPreflight.model_routing.allow_degraded_boot,warnings:biosPreflight.warnings
   }});
  }
  if(req.method==='GET'&&url.pathname==='/v1/outer-brain/profile') {
   if(!requireSocTool('profile.read',res)) return;
   return send(res,200,outerBrain.getProfile(url.searchParams.get('agent')||'sol',{includePrivate:url.searchParams.get('include_private')==='true'}));
  }
  if(req.method==='POST'&&url.pathname==='/v1/outer-brain/profile') {
   if(!requireSocTool('profile.append',res)) return;
   return send(res,201,outerBrain.addProfileFact(await bodyJson(req)));
  }
  if(req.method==='POST'&&url.pathname==='/v1/outer-brain/location') {
   if(!requireSocTool('location.append',res)) return;
   return send(res,201,outerBrain.setLocation(await bodyJson(req)));
  }
  if(req.method==='GET'&&url.pathname==='/v1/outer-brain/watch-roots') {
   if(!requireSocTool('file.metadata.read',res)) return;
   return send(res,200,{roots:outerBrain.listWatchRoots()});
  }
  if(req.method==='POST'&&url.pathname==='/v1/outer-brain/watch-roots') {
   if(!requireSocTool('file.watch.configure',res)) return;
   return send(res,201,outerBrain.addWatchRoot(await bodyJson(req)));
  }
  if(req.method==='POST'&&url.pathname==='/v1/session/bootstrap') {
   if(!requireSocTool('session.bootstrap',res)) return;
   const request=await bodyJson(req);
   const sessionId=request.session_id || randomUUID();
   const bootReceipt=runBootloader('session',sessionId);
   const inputDecision=runAuditGate('input',{
    packet:{type:'DIALOGUE',input_open:true,text:'SESSION_BOOTSTRAP'},
    bootstrap:bootReceipt
   });
   if(!inputDecision.allow_output)
    return send(res,403,{error:'SESSION_INPUT_AUDIT_GATE_BLOCKED',decision:inputDecision});
   const sourceRetrieval=verifySourceRetrieval(request.source_retrieval,sessionId);
   const snapshot=outerBrain.bootstrap({
    ...request,
    agent:request.agent||'sol',
    session_id:sessionId,
    personalization_sources:sourceEntries,
    source_retrieval:sourceRetrieval
   });
   // Every session bootstrap leaves one idempotent, append-only runtime event.
   // The payload records retrieval state and references, never copied source bodies.
   const bootstrapEvent=runSpool({
    event_id:'SOC_SESSION_BOOTSTRAP:'+sessionId,
    agent:request.agent||'sol',
    kind:'session_bootstrap',
    text:'Session bootstrap executed; source retrieval state recorded.',
    meta:{
     session_id:sessionId,
     status:snapshot.status,
     source_retrieval_status:sourceRetrieval.status,
     required_source_count:sourceRetrieval.required_source_count,
     verified_receipt_count:sourceRetrieval.verified_receipt_count,
     source_readback_verified:sourceRetrieval.source_readback_verified,
     source_refs:sourceRetrieval.required_source_refs,
     source_receipt_hashes:(sourceRetrieval.receipts||[]).map(receipt=>({
      source_ref:receipt.source_ref,
      content_sha256_or_blob_sha:receipt.content_sha256_or_blob_sha,
      provider_revision_or_commit:receipt.provider_revision_or_commit
     }))
    },
    created_at:new Date().toISOString()
   });
   const stateReceipt=runBootloader('checkpoint');
   if(bootReceipt.status==='DEGRADED'||stateReceipt.status==='DEGRADED'||sourceRetrieval.status!=='VERIFIED') snapshot.status='DEGRADED';
   snapshot.bootloader=bootReceipt;
   snapshot.state_restore={
    source:'state/last_good_snapshot.json',
    sha256:stateReceipt.last_good_snapshot?.sha256 || null,
    payload:stateReceipt.last_good_snapshot?.payload || null,
    event_cursor:stateReceipt.last_good_snapshot?.payload?.event_cursor || null,
    reloaded_before_model:true,
    refreshed_after_session_record:true
   };
   snapshot.input_audit_gate=inputDecision;
   snapshot.bootstrap_event={event_id:'SOC_SESSION_BOOTSTRAP:'+sessionId,last_memory_id:bootstrapEvent.last_memory_id,last_event_id:bootstrapEvent.last_event_id,last_good_snapshot_sha256:bootstrapEvent.last_good_snapshot_sha256};
   snapshot.audit_gate_source='runtime/ggdv_response_gate.py';
   return send(res,200,snapshot);
  }
  if(req.method==='POST'&&url.pathname==='/v1/audit/input') {
   if(!requireSocTool('audit.inspect',res)) return;
   const v=await bodyJson(req);
   const sessionId=v.session_id;
   if(typeof sessionId!=='string'||sessionId.length<8||sessionId.length>128)
    return send(res,400,{error:'exact_session_id_required'});
   const boot=runBootloader('session',sessionId);
   const decision=runAuditGate('input',{packet:v.packet||{},bootstrap:boot});
   return send(res,decision.allow_output?200:403,{decision,bootloader:boot});
  }
  if(req.method==='POST'&&url.pathname==='/v1/audit/output') {
   if(!requireSocTool('audit.inspect',res)) return;
   const v=await bodyJson(req);
   const decision=runAuditGate('output',v.packet||{});
   return send(res,decision.allow_output?200:403,{decision});
  }
  if(req.method==='POST'&&url.pathname==='/v1/outer-brain/maintenance') {
   const v=await bodyJson(req);
   const mode=v.mode||'check';
   if(!requireSocTool(mode==='compact'?'maintenance.compact':'maintenance.check',res)) return;
   return send(res,200,outerBrain.maintenance(mode));
  }
  if(req.method==='POST'&&url.pathname==='/v1/agents/register'){
   const v=await bodyJson(req);
   if(!validAgent(v.agent))return send(res,400,{error:'invalid_agent'});
   const cap=Array.isArray(v.capabilities)?v.capabilities:[];
   if(cap.length>24||cap.some(x=>typeof x!=='string'||x.length>64))return send(res,400,{error:'invalid_capabilities'});
   const now=new Date().toISOString();
   assertCurrentWriterLease();
   const registered=addAgent.run(v.agent,JSON.stringify(cap),now);
   if(registered.changes)runBootloader('checkpoint');
   return send(res,200,{registered:v.agent,last_seen:now});
  }
  if(req.method==='GET'&&url.pathname==='/v1/agents'){
   const now=Date.now();
   return send(res,200,{agents:listAgents.all().map(v=>({agent:v.agent,capabilities:JSON.parse(v.capabilities),last_seen:v.last_seen,online:now-Date.parse(v.last_seen)<90000}))});
  }
  if(req.method==='POST'&&url.pathname==='/v1/memory/events'){
   if(!requireSocTool('memory.append',res)) return;
   const v=await bodyJson(req);
   if(!validAgent(v.agent)||typeof v.kind!=='string'||v.kind.length>64||!v.kind||
      typeof v.text!=='string'||Buffer.byteLength(v.text)>16384||
      (v.dedupe!==undefined&&(typeof v.dedupe!=='string'||v.dedupe.length>96))||
      (v.event_id!==undefined&&(typeof v.event_id!=='string'||v.event_id.length<1||v.event_id.length>96)))
     return send(res,400,{error:'invalid_event'});
   if(!findAgent.get(v.agent))return send(res,404,{error:'agent_not_registered'});
   const meta=(v.meta&&typeof v.meta==='object'&&!Array.isArray(v.meta))?v.meta:{};
   if(Buffer.byteLength(JSON.stringify(meta))>8192)return send(res,400,{error:'meta_too_large'});
   const eventId=v.event_id||v.dedupe||randomUUID();
   const prior=findMemoryDedupe.get(v.agent,eventId);
   if(prior){
    const priorEnvelope=JSON.parse(prior.meta);
    if(priorEnvelope.kind!==v.kind||priorEnvelope.text!==v.text||
       stableJson(priorEnvelope.meta||{})!==stableJson(meta))
     return send(res,409,{error:'EVENT_ID_CONTENT_COLLISION',event_id:eventId});
    return send(res,200,{durable:true,deduplicated:true,event:trimEvent(prior)});
   }
   const event={event_id:eventId,agent:v.agent,kind:v.kind,text:v.text,meta,created_at:new Date().toISOString()};
   const receipt=runSpool(event);
   const stored=findMemoryDedupe.get(v.agent,eventId);
   if(!stored)return send(res,503,{durable:false,spool_pending:true,event_id:eventId,spool:receipt});
   const eventReadback=trimEvent(stored);
   if(receipt.append?.status!=='ALREADY_COMMITTED'&&Number(receipt.flush?.committed||0)>0)streamEvent(eventReadback);
   if(Number(receipt.last_memory_id||0)<Number(stored.id))
    throw new Error('LAST_GOOD_MEMORY_CURSOR_BEHIND_COMMITTED_EVENT');
   return send(res,receipt.append?.status==='ALREADY_COMMITTED'?200:201,{
    durable:true,deduplicated:receipt.append?.status==='ALREADY_COMMITTED',
    event:eventReadback,spool:receipt
   });
  }
  if(req.method==='GET'&&url.pathname==='/v1/memory/events'){
   if(!requireSocTool('memory.read',res)) return;
   const agent=url.searchParams.get('agent');if(!validAgent(agent))return send(res,400,{error:'invalid_agent'});
   const after=Math.max(0,Number(url.searchParams.get('after')||0));if(!Number.isSafeInteger(after))return send(res,400,{error:'invalid_cursor'});
   return send(res,200,{events:recentMemory.all(after,agent).map(trimEvent)});
  }
  if(req.method==='GET'&&url.pathname==='/v1/memory/stream'){
   if(!requireSocTool('event.subscribe',res)) return;
   const agent=url.searchParams.get('agent');if(!validAgent(agent))return send(res,400,{error:'invalid_agent'});
   const after=Math.max(0,Number(url.searchParams.get('after')||req.headers['last-event-id']||0));
   if(!Number.isSafeInteger(after))return send(res,400,{error:'invalid_cursor'});
   res.writeHead(200,{'content-type':'text/event-stream','cache-control':'no-cache, no-transform','connection':'keep-alive','x-accel-buffering':'no'});res.flushHeaders();
   const listener={agent,after,res};eventStreams.add(listener);
   for(const e of recentMemory.all(after,agent)){const ev=trimEvent(e);res.write('id: '+ev.id+'\nevent: memory\ndata: '+JSON.stringify(ev)+'\n\n');listener.after=ev.id;}
   const pulse=setInterval(()=>{if(!res.writableEnded)res.write(': heartbeat\n\n');},20000);
   req.on('close',()=>{clearInterval(pulse);eventStreams.delete(listener);});
   return;
  }
  if(req.method==='POST'&&url.pathname==='/v1/route'){
   if(!requireSocTool('tool.invoke',res)) return;
   const v=await bodyJson(req);
   if(!validAgent(v.from)||!validAgent(v.to)||!findAgent.get(v.from)||!findAgent.get(v.to))
     return send(res,400,{error:'unregistered_agent'});
   const payload=JSON.stringify(v.payload??null);
   if(Buffer.byteLength(payload)>65536)return send(res,400,{error:'payload_too_large'});
   assertCurrentWriterLease();
   const now=new Date().toISOString(),out=addMessage.run(v.from,v.to,payload,now);
   runBootloader('checkpoint');
   return send(res,201,{queued:true,message_id:Number(out.lastInsertRowid),from:v.from,to:v.to,created_at:now});
  }
  if(req.method==='GET'&&url.pathname==='/v1/inbox'){
   if(!requireSocTool('tool.invoke',res)) return;
   const agent=url.searchParams.get('agent');if(!validAgent(agent))return send(res,400,{error:'invalid_agent'});
   const after=Math.max(0,Number(url.searchParams.get('after')||0));if(!Number.isSafeInteger(after))return send(res,400,{error:'invalid_cursor'});
   return send(res,200,{messages:findMessages.all(agent,after).map(e=>({id:e.id,from:e.source,to:e.destination,payload:JSON.parse(e.payload),created_at:e.created_at}))});
  }
  if(req.method==='POST'&&url.pathname==='/v1/ack'){
   if(!requireSocTool('tool.invoke',res)) return;
   const v=await bodyJson(req);
   if(!validAgent(v.agent)||!Number.isSafeInteger(v.id)||v.id<1)return send(res,400,{error:'invalid_ack'});
   assertCurrentWriterLease();
   const result=ackMessage.run(new Date().toISOString(),v.id,v.agent);
   if(result.changes)runBootloader('checkpoint');
   return send(res,result.changes?200:404,{acknowledged:result.changes>0});
  }
  return send(res,404,{error:'not_found'});
 }catch(e){return send(res,400,{error:e.message||'bad_request'});}
});
const known=new Set(['router.hosposik.test','memory.hosposik.test','agent.hosposik.test','hosposik.test']);
const udp=publicMode?null:createSocket('udp4');
udp?.on('message',(message,rinfo)=>{
 try{
  const query=dnsPacket.decode(message);
  const answers=[];let knownQuestion=false;
  for(const q of query.questions??[]){
   const qname=String(q.name).replace(/\.$/,'').toLowerCase(),typ=q.type;
   if(known.has(qname)){
    knownQuestion=true;
    if(typ==='A'||typ==='ANY')answers.push({name:q.name,type:'A',class:'IN',ttl:30,data:host});
    if(typ==='TXT')answers.push({name:q.name,type:'TXT',class:'IN',ttl:30,data:['SOL HOSPOSIK local agent router; HTTP 8788']});
   }
   if((qname==='_agent._tcp.hosposik.test'||qname==='_memory._tcp.hosposik.test')&&(typ==='SRV'||typ==='ANY')){
    knownQuestion=true;answers.push({name:q.name,type:'SRV',class:'IN',ttl:30,data:{priority:0,weight:0,port:http.address()?.port||httpPort,target:'router.hosposik.test'}});
   }
  }
  const response=dnsPacket.encode({type:'response',id:query.id,flags:dnsPacket.AUTHORITATIVE_ANSWER|(knownQuestion?0:3),questions:query.questions??[],answers});
  udp.send(response,rinfo.port,rinfo.address);
 }catch {}
});
udp?.on('error',(err)=>{console.error('DNS_ERROR',err.code);});
http.listen(httpPort,host,()=>{
 if (publicMode) {
  console.log(JSON.stringify({event:'HOSPOSIK_READY',host,http_port:http.address().port,transport:'https_reverse_proxy',dns_zone:'gambbrazil.gambbrazil.fun',database:'sqlite_wal_full',public_mode:true}));
 } else {
  udp.bind(dnsPort,host,()=>{
   console.log(JSON.stringify({event:'HOSPOSIK_READY',host,http_port:http.address().port,dns_port:udp.address().port,dns_zone:'hosposik.test',database:'sqlite_wal_full',token_file:tokenPath}));
  });
 }
});
let closing=false;
let leaseHeartbeat=null;
async function shutdown(){
 if(closing)return;closing=true;
 if(leaseHeartbeat)clearInterval(leaseHeartbeat);
 try { releaseBootloaderLease(); } catch (error) {
  console.error(JSON.stringify({event:'BOOTLOADER_LEASE_RELEASE_FAILED',error:String(error)}));
 }
 stopOuterBrain();
 for(const listener of eventStreams){try{listener.res.end();}catch{}}
 await new Promise(resolve=>http.close(()=>resolve()));
 if(udp?.address())await new Promise(resolve=>udp.close(()=>resolve()));
 db.close();
}
leaseHeartbeat=setInterval(()=>{
 try {
  const receipt=runBootloader('heartbeat');
  if(receipt.status==='BLOCKED'||receipt.binary_result!==1)
   throw new Error('BOOTLOADER_HEARTBEAT_NOT_READY');
 } catch(error) {
  console.error(JSON.stringify({event:'BOOTLOADER_HEARTBEAT_FAILED',error:String(error)}));
  void shutdown();
 }
},Math.max(1000,Number(biosPreflight.rhythm_profile?.heartbeat_sec||30)*1000));
leaseHeartbeat.unref?.();
process.on('SIGTERM',()=>void shutdown());
process.on('SIGINT',()=>void shutdown());