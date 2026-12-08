import {chromium,expect} from '@playwright/test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
const out=process.env.CHAT_OUT,browser=await chromium.launch({headless:true})
try {
 const page=await browser.newPage({baseURL:process.env.CHAT_URL,viewport:{width:1440,height:1100}})
 await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort())
 const api=async path=>(await page.request.get(path)).json(),cases=[]
 await page.goto('/')
 const voice=page.getByRole('region',{name:'Decision voice conversation'}),start=voice.getByRole('button',{name:'Start voice'}),end=voice.getByRole('button',{name:'End voice'})
 await voice.getByLabel('Selected decision').selectOption(process.env.CHAT_BUY)
 await expect(start).toBeEnabled()
 await api('/api/paper/account?account_id=live')
 const before=(await api('/api/chatfixture/evidence')).ledger
 const summary=await api('/api/voice/decisions/'+process.env.CHAT_BUY)
 assert.equal(summary.recorded_outcome.paper_pnl[0].cash_cents,98000)
 await expect(voice).toContainText(summary.snapshot_id)
 // Actual Chromium permission-denied outcome; no fake media installed yet.
 await start.click();await expect(voice.getByRole('alert')).toContainText(/permission denied|Not supported/)
 cases.push('Chromium actual media request unavailable: '+await voice.getByRole('alert').innerText())
 await voice.screenshot({path:out+'/denied.png'})
 // Exercise Vue using deliberately fake media/peer objects, never speech evidence.
 await page.evaluate(()=>{
  window.voiceTest={tracks:[],peers:[],mode:'ready'}
  Object.defineProperty(navigator.mediaDevices,'getUserMedia',{value:async()=>{
   if(window.voiceTest.mode==='no-device')throw Object.assign(new Error(),{name:'NotFoundError'})
   const track={readyState:'live',stop(){this.readyState='ended'}};window.voiceTest.tracks.push(track)
   return {getTracks:()=>[track]}
  }})
  window.RTCPeerConnection=class{
   constructor(){window.voiceTest.peers.push(this);this.iceGatheringState='complete';this.localDescription={sdp:'v=0 controlled offer'}}
   addTrack(){}createOffer(){return Promise.resolve(this.localDescription)}setLocalDescription(){return Promise.resolve()}
   createDataChannel(){return this.channel={readyState:'open',close(){this.closed=true},send(){}}}
   setRemoteDescription(){queueMicrotask(()=>this.channel.onmessage?.({data:'{"type":"session.started"}'}));return Promise.resolve()}
   close(){this.closed=true}
  }
 })
 const cleaned=async()=>assert(await page.evaluate(()=>window.voiceTest.tracks.every(t=>t.readyState==='ended')&&window.voiceTest.peers.every(p=>p.closed)))
 await start.click();await expect(voice.getByRole('alert')).toContainText('OPENAI_API_KEY is not configured');await cleaned();cases.push('real backend missing configuration')
 await page.evaluate(()=>window.voiceTest.mode='no-device');await start.click();await expect(voice.getByRole('alert')).toContainText('No microphone');await cleaned();cases.push('controlled unavailable device')
 await page.evaluate(()=>window.voiceTest.mode='ready')
 await page.route('**/api/voice/sessions',r=>r.fulfill({json:{session_id:'controlled-session',sdp:'bad',summary}}))
 await start.click();await expect(voice.getByRole('alert')).toContainText('Invalid voice session response');await cleaned();cases.push('controlled malformed response')
 await page.unroute('**/api/voice/sessions')
 await page.route('**/api/voice/sessions',r=>r.fulfill({json:{session_id:'controlled-session',sdp:'v=0 controlled answer',summary}}))
 await start.click();await expect(voice.getByRole('status')).toContainText('Connected · Microphone ACTIVE')
 await page.evaluate(()=>{const ch=window.voiceTest.peers.at(-1).channel;for(const [type,delta] of [['input','What was decided?'],['output','CONTROLLED caption: buy proposal; linked fill recorded.'],['input','And the account?'],['output','CONTROLLED caption: cash $980.00.']])ch.onmessage({data:JSON.stringify({type:`session.${type}_transcript.delta`,delta})})})
 await expect(voice).toContainText('cash $980.00');await voice.screenshot({path:out+'/controlled-followup.png'})
 await end.click();await expect(voice.getByRole('status')).toContainText('Ending · microphone released')
 await page.evaluate(()=>window.voiceTest.peers.at(-1).channel.onmessage({data:'{"type":"session.closed"}'}))
 await expect(voice.getByRole('status')).toContainText('Ended · Microphone off');await cleaned();cases.push('controlled captions/followup/End; no audible playback')
 await start.click();await expect(voice.getByRole('status')).toContainText('Connected')
 await page.evaluate(()=>window.dispatchEvent(new Event('offline')))
 await expect(voice.getByRole('alert')).toContainText('Network offline');await cleaned();cases.push('offline and reconnect')
 await start.click();await expect(voice.getByRole('status')).toContainText('Connected')
 await page.evaluate(()=>window.dispatchEvent(new Event('pagehide')));await cleaned();cases.push('pagehide cleanup')
 // Unmount the running Vue application while its real voice component is active.
 await start.click();await expect(voice.getByRole('status')).toContainText('Connected')
 await page.evaluate(()=>document.querySelector('#app').__vue_app__.unmount());await cleaned();cases.push('actual Vue app/component unmount with fake media')
 const after=(await api('/api/chatfixture/evidence')).ledger;assert.deepEqual(before,after)
 fs.writeFileSync(out+'/browser.json',JSON.stringify({cases,before,after,media:'Chromium media request returned Not supported; fake media/peer lifecycle; hardware and audible playback pending',summary},null,2))
}finally{await browser.close()}
