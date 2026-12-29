import {createConnection} from 'node:net';
import {randomBytes} from 'node:crypto';
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {mkdtempSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {createInterface} from 'node:readline';

const home=mkdtempSync(join(tmpdir(),'hosposik-public-'));
const env={...process.env,HOSPOSIK_PUBLIC_MODE:'true',HOSPOSIK_DATA_DIR:home,HOSPOSIK_TOKEN:'for-integration-only-32-char-value-xxxxxxxx',PORT:'0'};
const child=spawn(process.execPath,['src/server.mjs'],{env,stdio:['ignore','pipe','pipe']});
const ready=new Promise((resolve,reject)=>{
 const time=setTimeout(()=>reject(Error('HOSPOSIK public startup timeout')),12000);
 child.once('error',e=>{clearTimeout(time);reject(e)});
 child.once('exit',code=>{clearTimeout(time);reject(Error('HOSPOSIK exited '+code))});
 createInterface({input:child.stdout}).on('line',line=>{
  try{const j=JSON.parse(line);if(j.event==='HOSPOSIK_READY'){clearTimeout(time);resolve(j)}}catch{}
 });
});
function decodeServerFrame(buffer){
 const opcode=buffer[0]&0x0f;let length=buffer[1]&0x7f,offset=2;
 if(length===126){length=buffer.readUInt16BE(2);offset=4;}
 else if(length===127)throw Error('test frame unexpectedly huge');
 return {opcode,payload:buffer.subarray(offset,offset+length),bytes:offset+length};
}
async function websocketHandshake(port,token,ticket=null){
 const socket=createConnection({host:'127.0.0.1',port});
 return await new Promise((resolve,reject)=>{
  let buffer=Buffer.alloc(0),settled=false;
  const timer=setTimeout(()=>{if(!settled){settled=true;socket.destroy();reject(Error('WebSocket handshake/readback timeout'));}},5000);
  socket.once('error',error=>{if(!settled){settled=true;clearTimeout(timer);reject(error);}});
  socket.once('connect',()=>{
   const key=randomBytes(16).toString('base64');
   const auth=token?'Authorization: Bearer '+token+'\r\n':'';
   const target='/v1/memory/ws?agent=gateway&'+(ticket?'ticket='+encodeURIComponent(ticket):'after=0');
   socket.write('GET '+target+' HTTP/1.1\r\nHost: 127.0.0.1:'+port+'\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: '+key+'\r\nSec-WebSocket-Version: 13\r\n'+auth+'\r\n');
  });
  socket.on('data',chunk=>{
   if(settled)return;
   buffer=Buffer.concat([buffer,chunk]);
   const split=buffer.indexOf('\r\n\r\n');if(split<0)return;
   const headers=buffer.subarray(0,split).toString('utf8');
   const status=Number(headers.split('\r\n')[0].split(' ')[1]);
   if(status!==101){settled=true;clearTimeout(timer);socket.destroy();resolve({status,headers});return;}
   const rest=buffer.subarray(split+4);if(rest.length<2)return;
   const frame=decodeServerFrame(rest);if(rest.length<frame.bytes)return;
   settled=true;clearTimeout(timer);
   resolve({status,headers,event:JSON.parse(frame.payload.toString('utf8')),socket});
  });
 });
}
async function collectWebSocketBacklog(port,token,count){
 const socket=createConnection({host:'127.0.0.1',port});
 return await new Promise((resolve,reject)=>{
  let buffer=Buffer.alloc(0),upgraded=false,events=[],settled=false;
  const finish=(error,value)=>{
   if(settled)return;settled=true;clearTimeout(timer);socket.destroy();
   if(error)reject(error);else resolve(value);
  };
  const timer=setTimeout(()=>finish(Error('WebSocket backlog replay timeout')),10000);
  socket.once('error',error=>finish(error));
  socket.once('connect',()=>{
   const key=randomBytes(16).toString('base64');
   socket.write('GET /v1/memory/ws?agent=gateway&after=0 HTTP/1.1\r\nHost: 127.0.0.1:'+port+'\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: '+key+'\r\nSec-WebSocket-Version: 13\r\nAuthorization: Bearer '+token+'\r\n\r\n');
  });
  socket.on('data',chunk=>{
   if(settled)return;
   buffer=Buffer.concat([buffer,chunk]);
   if(!upgraded){
    const split=buffer.indexOf('\r\n\r\n');if(split<0)return;
    const headers=buffer.subarray(0,split).toString('utf8');
    const status=Number(headers.split('\r\n')[0].split(' ')[1]);
    if(status!==101){finish(Error('Expected HTTP 101, got '+status));return;}
    buffer=buffer.subarray(split+4);upgraded=true;
   }
   try{
    while(buffer.length>=2){
     const frame=decodeServerFrame(buffer);
     if(buffer.length<frame.bytes)break;
     buffer=buffer.subarray(frame.bytes);
     if(frame.opcode===1){
      events.push(JSON.parse(frame.payload.toString('utf8')));
      if(events.length===count){finish(null,events);return;}
     }else if(frame.opcode===8){finish(Error('WebSocket closed before backlog completed'));return;}
    }
   }catch(error){finish(error);}
  });
 });
}
async function nextWebSocketEvent(socket,expectedText=null){
 return await new Promise((resolve,reject)=>{
  let buffer=Buffer.alloc(0);
  const timer=setTimeout(()=>{cleanup();reject(Error('WebSocket live event timeout'));},8000);
  const onError=e=>{cleanup();reject(e);};
  const onData=data=>{
   try{
    buffer=Buffer.concat([buffer,data]);
    while(buffer.length>=2){
     const frame=decodeServerFrame(buffer);
     if(buffer.length<frame.bytes)break;
     buffer=buffer.subarray(frame.bytes);
     if(frame.opcode===9)continue;
     if(frame.opcode!==1)continue;
     const event=JSON.parse(frame.payload.toString('utf8'));
     if(expectedText!==null&&event.text!==expectedText)continue;
     cleanup();resolve(event);return;
    }
   }catch(e){cleanup();reject(e);}
  };
  const cleanup=()=>{clearTimeout(timer);socket.off('data',onData);socket.off('error',onError);};
  socket.on('data',onData);socket.once('error',onError);
 });
}
let receipt;
try{
 receipt=await ready;
 assert.equal(receipt.public_mode,true);
 assert.equal(receipt.dns_port,undefined);
 const addr='http://127.0.0.1:'+receipt.http_port;
 const health=await(await fetch(addr+'/health')).json();
 assert.equal(health.status,'ready');
 assert.equal(health.local_only,false);
 const denied=await fetch(addr+'/v1/agents');
 assert.equal(denied.status,401);
 const headers={'authorization':'Bearer '+env.HOSPOSIK_TOKEN,'content-type':'application/json'};
 const post=async(path,body)=>{
  const r=await fetch(addr+path,{method:'POST',headers,body:JSON.stringify(body)});
  return {status:r.status,data:await r.json()};
 };
 const a=await post('/v1/agents/register',{agent:'gateway',capabilities:['memory']});
 assert.equal(a.status,200);
 const b=await post('/v1/memory/events',{agent:'gateway',kind:'integration',text:'PUBLIC_MODE_TEST'});
 assert.equal(b.status,201);
 const e=await(await fetch(addr+'/v1/memory/events?agent=gateway',{headers})).json();
 assert.equal(e.events.length,1);
 assert.equal(e.events[0].text,'PUBLIC_MODE_TEST');
 const wsDenied=await websocketHandshake(receipt.http_port,null);
 assert.equal(wsDenied.status,401);
 const ticketNoAuth=await fetch(addr+'/v1/memory/ws-ticket',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({agent:'gateway',after:0})});
 assert.equal(ticketNoAuth.status,401);
 const ticketReply=await post('/v1/memory/ws-ticket',{agent:'gateway',after:0});
 assert.equal(ticketReply.status,201);
 assert.equal(ticketReply.data.use_once,true);
 assert.equal(ticketReply.data.expires_in_seconds,30);
 const browserWs=await websocketHandshake(receipt.http_port,null,ticketReply.data.ticket);
 assert.equal(browserWs.status,101);
 assert.equal(browserWs.event.text,'PUBLIC_MODE_TEST');
 browserWs.socket.destroy();
 const reusedTicket=await websocketHandshake(receipt.http_port,null,ticketReply.data.ticket);
 assert.equal(reusedTicket.status,401);
 const backlogCount=130;
 for(let i=0;i<backlogCount;i++){
  const saved=await post('/v1/memory/events',{agent:'gateway',kind:'backlog',text:'BACKLOG_'+String(i).padStart(3,'0'),dedupe:'ws-backlog-'+i});
  assert.equal(saved.status,201);
 }
 const replay=await collectWebSocketBacklog(receipt.http_port,env.HOSPOSIK_TOKEN,backlogCount+1);
 assert.equal(replay.length,backlogCount+1);
 assert.equal(replay[0].text,'PUBLIC_MODE_TEST');
 assert.equal(replay.at(-1).text,'BACKLOG_129');
 const replayIds=replay.map(event=>event.id);
 assert.equal(new Set(replayIds).size,backlogCount+1);
 assert.deepEqual(replayIds,[...replayIds].sort((a,b)=>a-b));
 const ws=await websocketHandshake(receipt.http_port,env.HOSPOSIK_TOKEN);
 assert.equal(ws.status,101);
 assert.equal(ws.event.text,'PUBLIC_MODE_TEST');
 const liveEventPromise=nextWebSocketEvent(ws.socket,'PUBLIC_MODE_WS_REALTIME');
 const livePost=await post('/v1/memory/events',{agent:'gateway',kind:'websocket',text:'PUBLIC_MODE_WS_REALTIME',dedupe:'public-ws-live'});
 assert.equal(livePost.status,201);
 const liveEvent=await liveEventPromise;
 assert.equal(liveEvent.text,'PUBLIC_MODE_WS_REALTIME');
 ws.socket.destroy();
 console.log(JSON.stringify({status:'PASS',public_mode:true,port:receipt.http_port,health:'ready',auth:'required',memory:'SQLite WAL/FULL',websocket:'101_AUTH_AND_REALTIME_READBACK',browser_ticket:'30S_SINGLE_USE'}));
}finally{
 child.kill('SIGTERM');
 await Promise.race([new Promise(res=>child.once('exit',res)),new Promise(res=>setTimeout(res,3000))]);
 if(child.exitCode===null)child.kill('SIGKILL');
 rmSync(home,{force:true,recursive:true});
}
