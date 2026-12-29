import {createConnection} from 'node:net';
import tls from 'node:tls';
import {randomBytes,createHash} from 'node:crypto';

const proxy={host:'160.187.171.100',port:29400};
const origin={host:process.env.HOSPOSIK_PUBLIC_HOST||'gambbrazil.gambbrazil.fun',port:443};
const timeoutMs=5000;
const sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms));

async function retryProbe(fn,maxRetries=3){
 const delays=[1000,5000,15000];
 let last;
 for(let attempt=0;attempt<=maxRetries;attempt++){
  last=await fn();
  if(!last?.retryable||attempt===maxRetries)return {...last,attempts:attempt+1};
  await sleep(delays[attempt]);
 }
 return {...last,attempts:maxRetries+1};
}
async function tcpProbe(host,port){
 return retryProbe(()=>new Promise(resolve=>{
  const socket=createConnection({host,port});
  let settled=false;
  const finish=value=>{if(settled)return;settled=true;socket.destroy();resolve(value);};
  socket.setTimeout(timeoutMs,()=>finish({reachable:false,error:'timeout',retryable:true}));
  socket.once('connect',()=>finish({reachable:true,local_address:socket.localAddress,local_port:socket.localPort,retryable:false}));
  socket.once('error',e=>finish({reachable:false,error:e.code||e.message,retryable:['ECONNRESET','ECONNREFUSED','ETIMEDOUT','EHOSTUNREACH','ENETUNREACH','EAI_AGAIN'].includes(e.code)}));
 }),3);
}
async function proxyConnectProbe(){
 return retryProbe(()=>new Promise(resolve=>{
  const socket=createConnection(proxy);
  let settled=false,buffer=Buffer.alloc(0);
  const finish=value=>{if(settled)return;settled=true;clearTimeout(timer);socket.destroy();resolve(value);};
  const timer=setTimeout(()=>finish({error:'timeout',retryable:true}),timeoutMs);
  socket.once('error',e=>finish({error:e.code||e.message,retryable:['ECONNRESET','ECONNREFUSED','ETIMEDOUT','EHOSTUNREACH','ENETUNREACH','EAI_AGAIN'].includes(e.code)}));
  socket.once('connect',()=>socket.write('CONNECT '+origin.host+':'+origin.port+' HTTP/1.1\r\nHost: '+origin.host+':'+origin.port+'\r\nProxy-Connection: Keep-Alive\r\n\r\n'));
  socket.on('data',chunk=>{
   buffer=Buffer.concat([buffer,chunk]);const end=buffer.indexOf('\r\n\r\n');if(end<0)return;
   const header=buffer.subarray(0,end).toString('utf8');
   const status=Number(header.split('\r\n')[0].split(' ')[1]);
   const auth=header.split('\r\n').find(x=>/^proxy-authenticate:/i.test(x))||null;
   finish({status,proxy_authenticate:auth,header_preview:header.slice(0,700),retryable:false});
  });
 }),3);
}
async function doh(name,type){
 return retryProbe(async()=>{
  try{
   const url='https://cloudflare-dns.com/dns-query?name='+encodeURIComponent(name)+'&type='+encodeURIComponent(type);
   const response=await fetch(url,{headers:{accept:'application/dns-json'},signal:AbortSignal.timeout(timeoutMs)});
   const body=await response.json();
   return {http_status:response.status,dns_status:body.Status,answers:(body.Answer||[]).map(a=>({type:a.type,data:a.data,ttl:a.TTL})),retryable:response.status>=500};
  }catch(e){return {error:e.cause?.code||e.name||String(e),message:e.message||String(e),retryable:true};}
 },3);
}
async function directTlsProbe(){
 return retryProbe(()=>new Promise(resolve=>{
  const socket=tls.connect({host:origin.host,port:origin.port,servername:origin.host,rejectUnauthorized:true});
  let settled=false;
  const finish=value=>{if(settled)return;settled=true;clearTimeout(timer);socket.destroy();resolve(value);};
  const timer=setTimeout(()=>finish({error:'timeout',retryable:true}),timeoutMs);
  socket.once('secureConnect',()=>finish({connected:true,authorized:socket.authorized,protocol:socket.getProtocol(),alpn:socket.alpnProtocol||null,retryable:false}));
  socket.once('error',e=>finish({error:e.code||e.name||String(e),message:e.message,retryable:['ECONNRESET','ETIMEDOUT','EHOSTUNREACH','ENETUNREACH','EAI_AGAIN'].includes(e.code)}));
 }),3);
}
async function websocketProbe(){
 return retryProbe(()=>new Promise(resolve=>{
  const socket=tls.connect({host:origin.host,port:443,servername:origin.host,rejectUnauthorized:true});
  let settled=false,buffer=Buffer.alloc(0),key='';
  const finish=value=>{if(settled)return;settled=true;clearTimeout(timer);socket.destroy();resolve(value);};
  const timer=setTimeout(()=>finish({error:'timeout',retryable:true}),timeoutMs);
  socket.once('error',e=>finish({error:e.code||e.name||String(e),message:e.message,retryable:['ECONNRESET','ETIMEDOUT','EHOSTUNREACH','ENETUNREACH','EAI_AGAIN'].includes(e.code)}));
  socket.once('secureConnect',()=>{
   key=randomBytes(16).toString('base64');
   socket.write('GET /v1/memory/ws?agent=sol&after=0 HTTP/1.1\r\nHost: '+origin.host+'\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: '+key+'\r\nSec-WebSocket-Version: 13\r\n\r\n');
  });
  socket.on('data',chunk=>{
   buffer=Buffer.concat([buffer,chunk]);const end=buffer.indexOf('\r\n\r\n');if(end<0)return;
   const header=buffer.subarray(0,end).toString('utf8');
   const status=Number(header.split('\r\n')[0].split(' ')[1]);
   if(status===101){
    const accept=header.split('\r\n').find(x=>/^sec-websocket-accept:/i.test(x))?.split(':').slice(1).join(':').trim();
    const expected=createHash('sha1').update(key+'258EAFA5-E914-47DA-95CA-C5AB0DC85B11').digest('base64');
    finish({status,handshake_valid:accept===expected,security:'UNAUTHENTICATED_UPGRADE_SUCCEEDED',retryable:false});
   }else finish({status,security:status===401?'AUTH_GUARD_PRESENT':status===404?'PATH_NOT_FOUND':status===407?'PROXY_AUTH_REQUIRED':'HTTP_RESPONSE',header_preview:header.slice(0,700),retryable:status>=500});
  });
 }),3);
}
const [proxyTcp,proxyConnect,originTcp,dnsA,dnsAAAA,dnsCname,dnsTxt,originTls,websocket]=await Promise.all([
 tcpProbe(proxy.host,proxy.port),proxyConnectProbe(),tcpProbe(origin.host,origin.port),
 doh(origin.host,'A'),doh(origin.host,'AAAA'),doh(origin.host,'CNAME'),doh(origin.host,'TXT'),
 directTlsProbe(),websocketProbe()
]);
const result={
 schema:'SOL_EXTERNAL_ENDPOINT_PROBE/2.0',
 observed_at:new Date().toISOString(),
 source:'GitHub-hosted runner; not the user device',
 proxy:{...proxy,purpose:'PAC-configured HTTP forward proxy',tcp:proxyTcp,connect_to_origin:proxyConnect},
 origin:{...origin,tcp:originTcp,dns:{A:dnsA,AAAA:dnsAAAA,CNAME:dnsCname,TXT:dnsTxt},tls:originTls,websocket_unauthenticated:websocket},
 pac_source:'https://github.com/2708halinh-cloud/Api/blob/main/proxi',
 credentials_sent:false
};
if(proxyConnect.status===407)result.classification='FORWARD_PROXY_AUTH_REQUIRED; ORIGIN_NOT_VERIFIED';
else if((dnsA.answers?.length||0)===0&&(dnsAAAA.answers?.length||0)===0&&(dnsCname.answers?.length||0)===0)result.classification='HOSPOSIK_PUBLIC_DNS_UNBOUND';
else if(websocket.status===101)result.classification='SECURITY_FAIL_UNAUTHENTICATED_WEBSOCKET';
else if(websocket.status===401)result.classification='ORIGIN_REACHED_AUTH_GUARD_PRESENT';
else if(websocket.status===404)result.classification='ORIGIN_REACHED_WEBSOCKET_PATH_NOT_FOUND';
else if(websocket.error)result.classification='ORIGIN_TLS_OR_WSS_NOT_REACHED';
else result.classification='ORIGIN_REACHED_BUT_WSS_NOT_CONFIRMED';
console.log(JSON.stringify(result,null,2));
if(websocket.status===101)process.exitCode=1;
