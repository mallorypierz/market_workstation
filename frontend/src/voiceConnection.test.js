import test from 'node:test'
import assert from 'node:assert/strict'
import {VoiceConnection} from './voiceConnection.js'
function fixture(options={}) {
  const updates=[],sent=[],track={stopped:false,stop(){this.stopped=true}},stream={getTracks:()=>[track]}
  const audio={srcObject:null,pause(){},play:()=>Promise.resolve()}
  class Peer {
    constructor(){this.iceGatheringState='complete';this.connectionState='new';this.closed=false;this.localDescription={sdp:'v=0 offer'}}
    addTrack(){} createDataChannel(){this.channel={readyState:'open',send:e=>sent.push(JSON.parse(e)),close(){this.closed=true}};return this.channel}
    createOffer(){return Promise.resolve({type:'offer',sdp:'v=0 offer'})} setLocalDescription(){return Promise.resolve()}
    setRemoteDescription(d){this.answer=d;return Promise.resolve()} close(){this.closed=true}
  }
  const c=new VoiceConnection({audio,update:v=>updates.push(v),caption:()=>{},media:{getUserMedia:()=>Promise.resolve(stream)},Peer,request:async()=>({ok:true,json:async()=>({session_id:'live_mock',sdp:'v=0 answer',summary:{}})}),...options})
  return {c,track,stream,updates,sent,audio}
}
test('SDP is insufficient; waits for session.started, keeps same channel for follow-up, releases on End',async()=>{
 const f=fixture();await f.c.start('decision');const pc=f.c.pc,ch=f.c.channel
 assert.equal(f.c.started,false);assert.equal(pc.answer.sdp,'v=0 answer')
 ch.onmessage({data:JSON.stringify({type:'session.started'})});assert.equal(f.c.started,true)
 f.c.end();assert.equal(f.track.stopped,true);assert.equal(f.sent[0].type,'session.close')
 ch.onmessage({data:JSON.stringify({type:'session.closed'})});assert.equal(pc.closed,true);assert.equal(f.audio.srcObject,null)
})
test('denied microphone reports failure and sends no request',async()=>{
 let calls=0;const f=fixture({media:{getUserMedia:async()=>{throw Object.assign(new Error(),{name:'NotAllowedError'})}},request:()=>calls++})
 await f.c.start('decision');assert.equal(calls,0);assert.match(f.updates.at(-1).error,/permission denied/)
})
test('failed exchange releases tracks and connection',async()=>{
 const f=fixture({request:async()=>({ok:false,json:async()=>({detail:'controlled failure'})})});await f.c.start('decision')
 assert.equal(f.track.stopped,true);assert.equal(f.c.pc,null);assert.equal(f.updates.at(-1).error,'controlled failure')
})
test('End while permission is pending stops late microphone tracks',async()=>{
 let resolve;const f=fixture({media:{getUserMedia:()=>new Promise(r=>resolve=r)}})
 const pending=f.c.start('decision');f.c.end();resolve(f.stream);await pending
 assert.equal(f.track.stopped,true);assert.equal(f.c.pc,null)
})
test('network disconnect closes connection and microphone',async()=>{
 const f=fixture();await f.c.start('decision');const pc=f.c.pc;pc.connectionState='disconnected';pc.onconnectionstatechange()
 assert.equal(pc.closed,true);assert.equal(f.track.stopped,true)
})
test('default fetch preserves the browser global receiver',async()=>{
 const original=globalThis.fetch;let called=false
 globalThis.fetch=async function(){assert.equal(this,globalThis);called=true;return {ok:true,json:async()=>({session_id:'live_mock',sdp:'v=0 answer',summary:{}})}}
 const f=fixture({request:undefined})
 try{await f.c.start('decision');assert.equal(called,true);assert.equal(f.c.pc.answer.sdp,'v=0 answer')}
 finally{f.c.end(true);globalThis.fetch=original}
})
const pause=ms=>new Promise(r=>setTimeout(r,ms))
test('unavailable microphone is explained and never creates a peer',async()=>{
 const f=fixture({media:{getUserMedia:async()=>{throw Object.assign(new Error(),{name:'NotFoundError'})}}});await f.c.start('decision')
 assert.match(f.updates.at(-1).error,/No microphone/);assert.equal(f.c.pc,null)
})
test('malformed session and invalid JSON release every resource',async()=>{
 for(const json of [async()=>null,async()=>({sdp:'bad'}),async()=>{throw new SyntaxError('Invalid JSON')}]){
  const f=fixture({request:async()=>({ok:true,json})});await f.c.start('decision')
  assert.equal(f.c.pc,null);assert.equal(f.track.stopped,true);assert.equal(f.updates.at(-1).state,'Failed')
 }
})
test('startup deadline aborts exchange and late reply cannot revive session',async()=>{
 let resolve,signal;const f=fixture({startupTimeoutMs:10,request:(_url,args)=>{signal=args.signal;return new Promise(r=>resolve=r)}})
 const pending=f.c.start('decision');await pause(30);assert.equal(signal.aborted,true);assert.equal(f.track.stopped,true)
 resolve({ok:true,json:async()=>({session_id:'late',sdp:'v=0',summary:{}})});await pending
 assert.equal(f.c.pc,null);assert.match(f.updates.at(-1).error,/timed out/)
})
test('End cancels ICE wait and removes listener immediately',async()=>{
 const f=fixture();const Base=f.c.Peer
 f.c.Peer=class extends Base{constructor(){super();this.iceGatheringState='gathering'}addEventListener(_name,fn){this.listener=fn}removeEventListener(){this.listener=null}}
 const pending=f.c.start('decision');await pause(0);const pc=f.c.pc;assert(pc.listener)
 f.c.end();await pending;assert.equal(pc.listener,null);assert.equal(pc.closed,true);assert.equal(f.track.stopped,true)
})
test('ICE timeout closes transport',async()=>{
 const f=fixture({iceTimeoutMs:5});const Base=f.c.Peer
 f.c.Peer=class extends Base{constructor(){super();this.iceGatheringState='gathering'}addEventListener(){}removeEventListener(){}}
 await f.c.start('decision');assert.match(f.updates.at(-1).error,/ICE gathering timed out/);assert.equal(f.track.stopped,true)
})
test('close timeout and late readiness never reactivate microphone; reconnect is new peer',async()=>{
 const f=fixture({closeTimeoutMs:5});await f.c.start('decision');const pc=f.c.pc,ch=f.c.channel
 ch.onmessage({data:'{"type":"session.started"}'});f.c.end();ch.onmessage({data:'{"type":"session.started"}'})
 assert.equal(f.updates.at(-1).state,'Ending · microphone released');await pause(20)
 assert.equal(pc.closed,true);assert.match(f.updates.at(-1).state,/unconfirmed/)
 await f.c.start('decision');assert.notEqual(f.c.pc,pc);f.c.end(true)
})
test('unmount/navigation immediate End and device loss clean resources',async()=>{
 for(const reason of ['unmount','device','provider','channel']){
  const f=fixture();await f.c.start('decision');const pc=f.c.pc
  if(reason==='unmount')f.c.end(true)
  if(reason==='device')f.track.onended()
  if(reason==='provider')f.c.channel.onmessage({data:'{"type":"error"}'})
  if(reason==='channel')f.c.channel.onclose()
  assert.equal(pc.closed,true);assert.equal(f.track.stopped,true);assert.equal(f.audio.srcObject,null)
 }
})
