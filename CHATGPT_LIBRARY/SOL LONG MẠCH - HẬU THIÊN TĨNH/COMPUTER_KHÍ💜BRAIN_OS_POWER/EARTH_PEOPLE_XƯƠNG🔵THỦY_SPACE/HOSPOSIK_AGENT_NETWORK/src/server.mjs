import {DatabaseSync} from 'node:sqlite';
import {createServer} from 'node:http';
import {createSocket} from 'node:dgram';
import {readFileSync, writeFileSync, mkdirSync, existsSync, chmodSync} from 'node:fs';
import {join, resolve} from 'node:path';
import {createHash, randomBytes, timingSafeEqual} from 'node:crypto';
import dnsPacket from 'dns-packet';

const publicMode = process.env.HOSPOSIK_PUBLIC_MODE === 'true';
if (publicMode && !process.env.HOSPOSIK_DATA_DIR) throw Error('HOSPOSIK_DATA_DIR must point to a persistent disk in public mode');
if (publicMode && !process.env.HOSPOSIK_TOKEN) throw Error('HOSPOSIK_TOKEN must be set in public mode');
const host = publicMode ? '0.0.0.0' : '127.0.0.1';
const httpPort = Number((publicMode ? process.env.PORT : undefined) ?? process.env.HOSPOSIK_HTTP_PORT ?? '8788');
const dnsPort = Number(process.env.HOSPOSIK_DNS_PORT ?? '15353');
const base = resolve(process.env.HOSPOSIK_DATA_DIR ?? './data');
mkdirSync(base, {recursive:true, mode:0o700});
const tokenPath = resolve(process.env.HOSPOSIK_TOKEN_FILE ?? join(base,'agent.token'));
if (!existsSync(tokenPath)) writeFileSync(tokenPath,randomBytes(32).toString('hex')+'\n',{mode:0o600,flag:'wx'});
try {chmodSync(tokenPath,0o600);}catch {}
const token = (publicMode ? process.env.HOSPOSIK_TOKEN : readFileSync(tokenPath,'utf8')).trim();
if (token.length<32) throw Error('A token with at least 32 characters is required');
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
const websocketStreams = new Set();
const websocketTickets = new Map();
const JSON_HEADERS={'content-type':'application/json; charset=utf-8','cache-control':'no-store','x-content-type-options':'nosniff'};
function send(res,status,object){if(res.writableEnded)return;res.writeHead(status,JSON_HEADERS);res.end(JSON.stringify(object));}
function authorize(req){
 const sent=req.headers.authorization?.replace(/^Bearer /i,'')??'';
 const a=Buffer.from(sent),b=Buffer.from(token);
 return a.length===b.length && timingSafeEqual(a,b);
}
function validAgent(value){return typeof value==='string' && /^[a-z][a-z0-9_-]{1,62}$/.test(value);}
function trimEvent(e){return {id:e.id,agent:e.agent,kind:e.kind,text:e.text,meta:JSON.parse(e.meta),created_at:e.created_at};}
async function bodyJson(req){
 const chunks=[];let length=0;
 for await (const part of req) {length+=part.length;if(length>128*1024)throw Error('body_exceeds_128KiB');chunks.push(part);}
 const object=JSON.parse(Buffer.concat(chunks).toString('utf8'));
 if(!object||typeof object!=='object'||Array.isArray(object))throw Error('object_required');
 return object;
}
function wsFrame(opcode,payload=Buffer.alloc(0)){
 const data=Buffer.isBuffer(payload)?payload:Buffer.from(payload);
 let header;
 if(data.length<126)header=Buffer.from([0x80|opcode,data.length]);
 else if(data.length<=0xffff)header=Buffer.from([0x80|opcode,126,(data.length>>8)&255,data.length&255]);
 else {header=Buffer.alloc(10);header[0]=0x80|opcode;header[1]=127;header.writeBigUInt64BE(BigInt(data.length),2);}
 return Buffer.concat([header,data]);
}
function closeWs(stream,code=1000,reason='closed',sendFrame=true){
 if(stream.closed)return;
 stream.closed=true;
 clearInterval(stream.pingTimer);
 websocketStreams.delete(stream);
 try{
  if(sendFrame&&stream.socket.writable){
   const text=Buffer.from(String(reason)).subarray(0,123);
   const payload=Buffer.alloc(2+text.length);payload.writeUInt16BE(code,0);text.copy(payload,2);
   stream.socket.end(wsFrame(8,payload));
  }else if(stream.socket.writable)stream.socket.end();
 }catch{}
}
function sendWsEvent(stream,event){
 if(stream.closed||event.id<=stream.after)return;
 if(stream.socket.writableLength>1024*1024){closeWs(stream,1013,'slow consumer');return;}
 try{stream.socket.write(wsFrame(1,Buffer.from(JSON.stringify(event))));stream.after=event.id;}
 catch{closeWs(stream,1011,'write failed',false);}
}
function consumeWsFrames(stream){
 let buffer=stream.buffer;
 while(buffer.length>=2&&!stream.closed){
  const first=buffer[0],second=buffer[1];
  const opcode=first&0x0f,masked=(second&0x80)!==0,fin=(first&0x80)!==0;
  let length=second&0x7f,offset=2;
  if(length===126){if(buffer.length<4)break;length=buffer.readUInt16BE(2);offset=4;}
  else if(length===127){if(buffer.length<10)break;const wide=buffer.readBigUInt64BE(2);if(wide>8192n){closeWs(stream,1009,'frame too large');return;}length=Number(wide);offset=10;}
  if(!masked||!fin){closeWs(stream,1002,'invalid client frame');return;}
  if(length>8192){closeWs(stream,1009,'frame too large');return;}
  if(buffer.length<offset+4+length)break;
  const mask=buffer.subarray(offset,offset+4);offset+=4;
  const payload=Buffer.from(buffer.subarray(offset,offset+length));
  for(let i=0;i<payload.length;i++)payload[i]^=mask[i&3];
  buffer=buffer.subarray(offset+length);
  if(opcode===8){closeWs(stream,1000,'client closed');return;}
  if(opcode===9){try{stream.socket.write(wsFrame(10,payload));}catch{closeWs(stream,1011,'pong failed',false);return;}}
  else if(opcode===10)stream.lastPongAt=Date.now();
  else if(opcode===1||opcode===2){closeWs(stream,1008,'read-only event stream');return;}
  else if(opcode!==0){closeWs(stream,1002,'unsupported opcode');return;}
 }
 stream.buffer=buffer;
}
function issueWebSocketTicket(agent,after){
 const now=Date.now();
 for(const [key,value] of websocketTickets)if(value.expiresAt<=now)websocketTickets.delete(key);
 if(websocketTickets.size>=512)throw Error('websocket_ticket_capacity_reached');
 const ticket=randomBytes(32).toString('base64url');
 const expiresAt=now+30_000;
 websocketTickets.set(ticket,{agent,after,expiresAt});
 return {ticket,expires_at:new Date(expiresAt).toISOString(),expires_in_seconds:30,use_once:true};
}
function consumeWebSocketTicket(ticket,agent){
 if(typeof ticket!=='string'||ticket.length<32||ticket.length>128)return null;
 const value=websocketTickets.get(ticket);
 if(!value)return null;
 websocketTickets.delete(ticket);
 if(value.expiresAt<=Date.now()||value.agent!==agent)return null;
 return value.after;
}
function streamEvent(event){
 for(const stream of eventStreams) {
  if(stream.agent===event.agent && event.id>stream.after){
   try{stream.res.write('id: '+event.id+'\nevent: memory\ndata: '+JSON.stringify(event)+'\n\n');stream.after=event.id;}catch {}
  }
 }
 for(const stream of websocketStreams) {
  if(stream.agent!==event.agent||event.id<=stream.after)continue;
  if(stream.replaying){
   if(stream.pendingEvents.size>=1000){closeWs(stream,1013,'replay event queue full');continue;}
   stream.pendingEvents.set(event.id,event);
  }else sendWsEvent(stream,event);
 }
}
const http=createServer(async(req,res)=>{
 try {
  const url=new URL(req.url,'http://127.0.0.1');
  if(req.method==='GET'&&url.pathname==='/health'){
   return send(res,200,{service:'HOSPOSIK_AGENT_NETWORK',status:'ready',transports:['http','sse','websocket'],websocket_path:'/v1/memory/ws',dns_zone:'hosposik.test',memory:'sqlite_wal_full',last_memory_id:publicMode?undefined:maxMemory.get().last_id,local_only:!publicMode});
  }
  if(!authorize(req))return send(res,401,{error:'unauthorized'});
  if(req.method==='POST'&&url.pathname==='/v1/memory/ws-ticket'){
   const v=await bodyJson(req);
   if(!validAgent(v.agent))return send(res,400,{error:'invalid_agent'});
   if(!findAgent.get(v.agent))return send(res,404,{error:'agent_not_registered'});
   const after=v.after===undefined?0:Number(v.after);
   if(!Number.isSafeInteger(after)||after<0)return send(res,400,{error:'invalid_cursor'});
   return send(res,201,{agent:v.agent,after,...issueWebSocketTicket(v.agent,after)});
  }
  if(req.method==='POST'&&url.pathname==='/v1/agents/register'){
   const v=await bodyJson(req);
   if(!validAgent(v.agent))return send(res,400,{error:'invalid_agent'});
   const cap=Array.isArray(v.capabilities)?v.capabilities:[];
   if(cap.length>24||cap.some(x=>typeof x!=='string'||x.length>64))return send(res,400,{error:'invalid_capabilities'});
   const now=new Date().toISOString();
   addAgent.run(v.agent,JSON.stringify(cap),now);
   return send(res,200,{registered:v.agent,last_seen:now});
  }
  if(req.method==='GET'&&url.pathname==='/v1/agents'){
   const now=Date.now();
   return send(res,200,{agents:listAgents.all().map(v=>({agent:v.agent,capabilities:JSON.parse(v.capabilities),last_seen:v.last_seen,online:now-Date.parse(v.last_seen)<90000}))});
  }
  if(req.method==='POST'&&url.pathname==='/v1/memory/events'){
   const v=await bodyJson(req);
   if(!validAgent(v.agent)||typeof v.kind!=='string'||v.kind.length>64||!v.kind||
      typeof v.text!=='string'||Buffer.byteLength(v.text)>16384||
      (v.dedupe!==undefined&&(typeof v.dedupe!=='string'||v.dedupe.length>96)))
     return send(res,400,{error:'invalid_event'});
   if(!findAgent.get(v.agent))return send(res,404,{error:'agent_not_registered'});
   const meta=(v.meta&&typeof v.meta==='object'&&!Array.isArray(v.meta))?v.meta:{};
   const metaStr=JSON.stringify(meta);if(Buffer.byteLength(metaStr)>8192)return send(res,400,{error:'meta_too_large'});
   const now=new Date().toISOString();
   const result=addMemory.run(v.agent,v.kind,v.text,metaStr,now,v.dedupe??null);
   const event=(result.changes?findMemory.get(Number(result.lastInsertRowid)):findMemoryDedupe.get(v.agent,v.dedupe));
   if(result.changes)streamEvent(trimEvent(event));
   return send(res,result.changes?201:200,{durable:true,deduplicated:result.changes===0,event:trimEvent(event)});
  }
  if(req.method==='GET'&&url.pathname==='/v1/memory/events'){
   const agent=url.searchParams.get('agent');if(!validAgent(agent))return send(res,400,{error:'invalid_agent'});
   const after=Math.max(0,Number(url.searchParams.get('after')||0));if(!Number.isSafeInteger(after))return send(res,400,{error:'invalid_cursor'});
   return send(res,200,{events:recentMemory.all(after,agent).map(trimEvent)});
  }
  if(req.method==='GET'&&url.pathname==='/v1/memory/stream'){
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
   const v=await bodyJson(req);
   if(!validAgent(v.from)||!validAgent(v.to)||!findAgent.get(v.from)||!findAgent.get(v.to))
     return send(res,400,{error:'unregistered_agent'});
   const payload=JSON.stringify(v.payload??null);
   if(Buffer.byteLength(payload)>65536)return send(res,400,{error:'payload_too_large'});
   const now=new Date().toISOString(),out=addMessage.run(v.from,v.to,payload,now);
   return send(res,201,{queued:true,message_id:Number(out.lastInsertRowid),from:v.from,to:v.to,created_at:now});
  }
  if(req.method==='GET'&&url.pathname==='/v1/inbox'){
   const agent=url.searchParams.get('agent');if(!validAgent(agent))return send(res,400,{error:'invalid_agent'});
   const after=Math.max(0,Number(url.searchParams.get('after')||0));if(!Number.isSafeInteger(after))return send(res,400,{error:'invalid_cursor'});
   return send(res,200,{messages:findMessages.all(agent,after).map(e=>({id:e.id,from:e.source,to:e.destination,payload:JSON.parse(e.payload),created_at:e.created_at}))});
  }
  if(req.method==='POST'&&url.pathname==='/v1/ack'){
   const v=await bodyJson(req);
   if(!validAgent(v.agent)||!Number.isSafeInteger(v.id)||v.id<1)return send(res,400,{error:'invalid_ack'});
   const result=ackMessage.run(new Date().toISOString(),v.id,v.agent);
   return send(res,result.changes?200:404,{acknowledged:result.changes>0});
  }
  return send(res,404,{error:'not_found'});
 }catch(e){return send(res,400,{error:e.message||'bad_request'});}
});
http.on('upgrade',(req,socket,head)=>{
 const reject=(status,label)=>{
  if(!socket.destroyed)socket.end('HTTP/1.1 '+status+'\r\nConnection: close\r\nContent-Length: '+Buffer.byteLength(label)+'\r\nContent-Type: text/plain\r\n\r\n'+label);
 };
 try{
  const url=new URL(req.url,'http://127.0.0.1');
  if(url.pathname!=='/v1/memory/ws'){reject(404,'not_found');return;}
  if(String(req.headers.upgrade||'').toLowerCase()!=='websocket'||!String(req.headers.connection||'').toLowerCase().split(',').map(v=>v.trim()).includes('upgrade')){reject(400,'upgrade_headers_required');return;}
  if(req.headers['sec-websocket-version']!=='13'){reject(426,'websocket_version_13_required');return;}
  const key=req.headers['sec-websocket-key'];
  if(typeof key!=='string'||Buffer.from(key,'base64').length!==16){reject(400,'invalid_websocket_key');return;}
  const agent=url.searchParams.get('agent');
  if(!validAgent(agent)){reject(400,'invalid_agent');return;}
  let ticketAfter=null;
  const authorized=authorize(req);
  if(!authorized){
   ticketAfter=consumeWebSocketTicket(url.searchParams.get('ticket'),agent);
   if(ticketAfter===null){reject(401,'unauthorized');return;}
  }
  if(!findAgent.get(agent)){reject(404,'agent_not_registered');return;}
  const after=authorized?Math.max(0,Number(url.searchParams.get('after')||req.headers['last-event-id']||0)):ticketAfter;
  if(!Number.isSafeInteger(after)){reject(400,'invalid_cursor');return;}
  if(websocketStreams.size>=256){reject(503,'websocket_capacity_reached');return;}
  const accept=createHash('sha1').update(key+'258EAFA5-E914-47DA-95CA-C5AB0DC85B11').digest('base64');
  socket.write('HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: '+accept+'\r\n\r\n');
  socket.setKeepAlive(true,20000);
  const stream={agent,after,socket,closed:false,buffer:Buffer.alloc(0),lastPongAt:Date.now(),replaying:true,pendingEvents:new Map()};
  websocketStreams.add(stream);
  stream.pingTimer=setInterval(()=>{
   if(stream.closed)return;
   if(Date.now()-stream.lastPongAt>65000){closeWs(stream,1001,'heartbeat timeout');return;}
   try{socket.write(wsFrame(9,Buffer.from(String(Date.now()))));}catch{closeWs(stream,1011,'heartbeat failed',false);}
  },20000);
  socket.on('data',chunk=>{stream.buffer=Buffer.concat([stream.buffer,chunk]);consumeWsFrames(stream);});
  socket.on('close',()=>closeWs(stream,1000,'socket closed',false));
  socket.on('error',()=>closeWs(stream,1011,'socket error',false));
  if(head?.length){stream.buffer=Buffer.concat([stream.buffer,head]);consumeWsFrames(stream);}
  let replayCursor=after;
  while(!stream.closed){
   const page=recentMemory.all(replayCursor,agent);
   if(!page.length)break;
   for(const row of page){
    const event=trimEvent(row);
    replayCursor=event.id;
    if(event.id>stream.after)sendWsEvent(stream,event);
    if(stream.closed)break;
   }
   if(page.length<100)break;
  }
  while(!stream.closed){
   const pending=[...stream.pendingEvents.values()].sort((a,b)=>a.id-b.id);
   stream.pendingEvents.clear();
   if(!pending.length){stream.replaying=false;break;}
   for(const event of pending)sendWsEvent(stream,event);
  }
 }catch{reject(400,'bad_websocket_request');}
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
   console.log(JSON.stringify({event:'HOSPOSIK_READY',host,http_port:http.address().port,dns_port:udp.address().port,dns_zone:'hosposik.test',transports:['http','sse','websocket'],websocket_path:'/v1/memory/ws',database:'sqlite_wal_full',token_file:tokenPath}));
  });
 }
});
let closing=false;
async function shutdown(){
 if(closing)return;closing=true;
 for(const listener of eventStreams){try{listener.res.end();}catch{}}
 for(const stream of [...websocketStreams])closeWs(stream,1001,'server shutdown');
 await new Promise(resolve=>http.close(()=>resolve()));
 if(udp?.address())await new Promise(resolve=>udp.close(()=>resolve()));
 db.close();
}
process.on('SIGTERM',()=>void shutdown());
process.on('SIGINT',()=>void shutdown());