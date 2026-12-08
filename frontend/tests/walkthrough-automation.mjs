import {chromium,expect} from '@playwright/test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
const browser=await chromium.launch({headless:true}),out=process.env.AUTOMATION_OUT,phase=process.env.AUTOMATION_PHASE
try {
 const context=await browser.newContext({baseURL:process.env.AUTOMATION_URL,viewport:{width:1440,height:1000},recordVideo:{dir:out,size:{width:1440,height:1000}}}); const page=await context.newPage(); const video=page.video(); const epoch=Date.now()
 await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort())
 const errors=[];page.on('pageerror',e=>errors.push(e.message))
 const api=async(path,body)=>{const r=await page.request[body===undefined?'get':'post'](path,body===undefined?{}:{data:body});assert(r.ok(),await r.text());return r.json()}
 const feed=body=>api('/api/smoke/control',body),evidence=()=>api('/api/smoke/evidence')
 const auto=page.getByRole('region',{name:'Paper automation',exact:true})
 if(phase==='restart')await page.addInitScript(id=>localStorage.setItem('paper-automation-control',id),process.env.AUTOMATION_CONTROL)
 await page.goto('/')
 let id
 if(phase==='restart'){
   id=process.env.AUTOMATION_CONTROL
   await expect(auto).toContainText('Stopped.')
   await expect(auto).toContainText('Cash $1010.00 · Shares 0 · Fills 2')
   const old=await api('/api/automation/'+id)
   for(const j of old.jobs)await api('/api/automation/jobs/'+j.id+'/apply',{})
   await feed({duplicate:true})
 }else{
   await feed({provider_mode:'roundtrip',order_size:1})
   const started=page.waitForResponse(r=>r.url().endsWith('/api/automation/start'))
   await auto.getByRole('button',{name:'Start paper automation',exact:true}).click()
   id=(await (await started).json()).control.id
   await expect(auto).toContainText('Cash $1000.00 · Shares 0 · Fills 0')
   async function candle(minute,price,status='no_order'){
     await feed({minute,price,complete:true})
     const stamp=`2026-11-09T14:${minute}:00Z`
     await expect.poll(async()=>(await evidence()).jobs.find(j=>j.candle===stamp)?.status,{timeout:20000}).toBe(status)
     return (await evidence()).jobs.find(j=>j.candle===stamp)
   }
   await candle(35,7);await candle(36,1);await candle(37,13)
   if(['stop_model','scope_change'].includes(phase)){
     await feed({provider_mode:'paused'})
     await feed({minute:38,price:19,complete:true})
     await expect.poll(async()=>(await evidence()).calls.some(c=>c.candle.endsWith('38:00Z')&&c.role==='analyst'),{timeout:20000}).toBe(true)
     if(phase==='scope_change'){await page.getByLabel('Long SMA',{exact:true}).fill('4');await page.getByRole('button',{name:'Apply SMA windows',exact:true}).click()}
     else await auto.getByRole('button',{name:'Stop paper automation',exact:true}).click()
     await expect.poll(async()=>(await api('/api/automation/'+id)).control.enabled).toBe(0)
     await feed({release_provider:true})
     await expect.poll(async()=>(await evidence()).jobs.find(j=>j.candle.endsWith('38:00Z'))?.decision_id).toBeTruthy()
   }else{
     const buy=await candle(38,19,'pending')
     await expect(auto).toContainText('Order status: pending')
     await auto.locator('article').filter({hasText:'14:38:00Z'}).screenshot({path:`${out}/pending.png`})
     if(phase==='stop_pending'){
       await auto.getByRole('button',{name:'Stop paper automation',exact:true}).click()
       await expect.poll(async()=>(await api('/api/automation/'+id)).control.enabled).toBe(0)
     }
     await feed({minute:39,price:100,second:10})
     if(phase==='roundtrip'){
       await expect(auto).toContainText('Cash $900.00 · Shares 1 · Fills 1')
       await api('/api/automation/jobs/'+buy.id+'/apply',{});await feed({duplicate:true})
       await candle(39,100);await candle(40,1);await candle(41,1,'pending')
       await feed({minute:42,price:110,second:10})
       await expect(auto).toContainText('Cash $1010.00 · Shares 0 · Fills 2')
       await expect(auto).toContainText('Equity $1010.00')
       await expect(auto).toContainText('Realized P&L 10 · Unrealized 0')
       await candle(42,110,'skipped')
       await expect(auto).toContainText('Reviewer: reject_unsupported_signal')
       for(const minute of [38,41,42]){
         const article=auto.locator('article').filter({hasText:`14:${minute}:00Z`})
         await article.locator('summary').click()
         await article.screenshot({path:`${out}/trace-${minute}.png`})
       }
     }
   }
   await auto.getByRole('button',{name:'Stop paper automation',exact:true}).click()
   await expect(auto).toContainText('Stopped.')
 }
 const state=await api('/api/automation/'+id),saved=await evidence()
 const roundtrip=['roundtrip','restart'].includes(phase)
 assert.equal(state.account.cash_cents,roundtrip?101000:100000)
 assert.equal(state.account.fills.length,roundtrip?2:0)
 assert.equal(state.valuation.equity,roundtrip?1010:1000)
 assert.equal(state.control.enabled,0)
 assert.equal(saved.orders.filter(o=>o.status==='pending').length,0)
 if(!roundtrip){
   const j=state.jobs.find(j=>j.candle.endsWith('38:00Z'))
   assert.equal(j.status,'skipped');assert(j.reason.includes('stopped')||j.reason.includes('generation'))
   if(phase==='stop_pending')assert.equal(j.order.status,'rejected')
   else {assert(j.decision_id);assert.equal(j.order_id,null)}
   await expect(auto).toContainText('Cash $1000.00 · Shares 0 · Fills 0')
 }
 assert.deepEqual(errors,[])
 await auto.screenshot({path:`${out}/account.png`})
 fs.writeFileSync(`${out}/browser.json`,JSON.stringify({phase,provider:'controlled offline',market:'constructed',state,evidence:saved,text:await auto.innerText(),page_errors:errors},null,2))
const start=(Date.now()-epoch)/1000;
 async function caption(t){await page.evaluate(t=>{let x=document.getElementById('video-note');if(!x){x=document.createElement('div');x.id='video-note';x.style.cssText='position:fixed;bottom:0;left:0;right:0;z-index:99999;padding:16px;background:#142d43;color:white;font:20px system-ui';document.body.append(x)}x.textContent=t},t)}
 await page.evaluate(()=>window.scrollTo(0,0));
 await caption('SIMULATION ONLY • Constructed market data / controlled AI. Saved results; preparation time omitted.');await page.waitForTimeout(3000);await page.locator('canvas').first().scrollIntoViewIfNeeded();await page.waitForTimeout(3000);
 await auto.evaluate(el=>el.scrollIntoView({block:'start'}));await caption('Start/Stop → frozen chart → AI proposal + reviewer → Python gate → later fill. Cash $1,010; two fills; P&L $10.');await page.waitForTimeout(4000);await auto.locator('article').filter({hasText:'14:41:00Z'}).evaluate(el=>el.scrollIntoView({block:'start'}));await page.waitForTimeout(4000);
 await auto.locator('article').filter({hasText:'14:42:00Z'}).evaluate(el=>el.scrollIntoView({block:'start'}));await caption('Rejected signal → SKIPPED. A model proposal cannot bypass the Python gate. Replay/live accounts stay separate.');await page.waitForTimeout(6000);
 await context.close();await video.saveAs(out+'/automation-source.webm');
 fs.writeFileSync(out+'/clip.json',JSON.stringify({start,duration:20,kind:'actual browser, controlled test data and providers'},null,2));
}finally{await browser.close()}
