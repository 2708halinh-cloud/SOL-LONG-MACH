import {createConnection} from 'node:net';
import {randomBytes,createHash} from 'node:crypto';

const target={host:'160.187.171.100',port:29400};
const timeoutMs=4500;
async function tcpProbe(){
 return await new Promise(resolve=>{
  const socket=createConnection(target);
  let settled=false;
  const finish=value=>{if(settled)return;settled=true;socket.destroy();resolve(value);};
  socket.setTimeout(timeoutMs,()=>finish({reachable:false,error:'timeout'}));
  socket.once('connect',()=>finish({reachable:true,localAddress:socket.localAddress,localPort:socket.localPort}));
  socket.once('error',e=>finish({reachable:false,error:e.code||e.message}));
 });
}
async function httpProbe(path){
 try{
  const response=await fetch('http://'+target.host+':'+target.port+path,{signal:AbortSignal.timeout(timeoutMs),redirect:'manual'});
  const body=(await response.text()).slice(0,500);
  return {status:response.status,content_type:response.headers.get('content-type'),body_preview:body};
 }catch(e){return {error:e.name||'Error',message:e.message||String(e),cause_code:e.cause?.code||null,cause_message:e.cause?.message||null};}
}
async function websocketProbe(){
 return await new Promise(resolve=>{
  const socket=createConnection(target);let settled=false,buffer=Buffer.alloc(0);
  const finish=value=>{if(settled)return;settled=true;clearTimeout(timer);socket.destroy();resolve(value);};
  const timer=setTimeout(()=>finish({status:'TIMEOUT'}),timeoutMs);
  socket.setTimeout(timeoutMs,()=>finish({status:'TIMEOUT'}));
  socket.once('error',e=>finish({status:'CONNECT_ERROR',error:e.code||e.message}));
  socket.once('connect',()=>{
   const key=randomBytes(16).toString('base64');
   socket.write('GET /v1/memory/ws?agent=sol&after=0 HTTP/1.1\r\nHost: '+target.host+':'+target.port+'\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: '+key+'\r\nSec-WebSocket-Version: 13\r\n\r\n');
  });
  socket.on('data',chunk=>{
   buffer=Buffer.concat([buffer,chunk]);
   const end=buffer.indexOf('\r\n\r\n');if(end<0)return;
   const header=buffer.subarray(0,end).toString('utf8');
   const status=Number(header.split('\r\n')[0].split(' ')[1]);
   if(status===101){
    const accept=header.split('\r\n').find(x=>/^sec-websocket-accept:/i.test(x))?.split(':').slice(1).join(':').trim();
    const expected=createHash('sha1').update(key+'258EAFA5-E914-47DA-95CA-C5AB0DC85B11').digest('base64');
    finish({status,handshake_valid:accept===expected,security:'UNAUTHENTICATED_UPGRADE_SUCCEEDED'});
   }else finish({status,security:status===401?'AUTH_GUARD_PRESENT':status===404?'PATH_NOT_FOUND':'HTTP_RESPONSE',header_preview:header.slice(0,700)});
  });
 });
}
async function doh(name,type){
 try{
  const url='https://cloudflare-dns.com/dns-query?name='+encodeURIComponent(name)+'&type='+encodeURIComponent(type);
  const response=await fetch(url,{headers:{accept:'application/dns-json'},signal:AbortSignal.timeout(timeoutMs)});
  const body=await response.json();
  return {http_status:response.status,dns_status:body.Status,answers:(body.Answer||[]).map(a=>({type:a.type,data:a.data,ttl:a.TTL}))};
 }catch(e){return {error:e.cause?.code||e.name||String(e)};}
}
const dns={
 A:await doh('gambbrazil.gambbrazil.fun','A'),
 CNAME:await doh('gambbrazil.gambbrazil.fun','CNAME'),
 TXT:await doh('gambbrazil.gambbrazil.fun','TXT')
};
const result={
 schema:'SOL_EXTERNAL_ENDPOINT_PROBE/1.0',
 observed_at:new Date().toISOString(),
 source:'GitHub-hosted runner; not the user device',
 target,
 tcp:await tcpProbe(),
 http_health:await httpProbe('/health'),
 http_root:await httpProbe('/'),
 websocket_no_credentials:await websocketProbe(),
 cloudflare_doh:dns
};
if(result.websocket_no_credentials.status===101)result.classification='SECURITY_FAIL_UNAUTHENTICATED_WEBSOCKET';
else if(result.websocket_no_credentials.status===407)result.classification='INTERMEDIARY_PROXY_AUTH_REQUIRED; ORIGIN_NOT_VERIFIED';
else if(result.websocket_no_credentials.status===401)result.classification='HTTP_ENDPOINT_REACHED; WEBSOCKET_BEARER_AUTH_GUARD_PRESENT';
else if(result.websocket_no_credentials.status===404)result.classification='HTTP_ENDPOINT_REACHED; WEBSOCKET_PATH_NOT_FOUND';
else if(result.tcp.reachable)result.classification='TCP_SOCKET_ESTABLISHED; APPLICATION_ENDPOINT_NOT_VERIFIED';
else result.classification='OPEN0_UNREACHABLE_FROM_GITHUB_RUNNER';
console.log(JSON.stringify(result,null,2));
if(result.websocket_no_credentials.status===101)process.exitCode=1;
