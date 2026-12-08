import {chromium,expect} from '@playwright/test'
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import fs from 'node:fs'
const browser=await chromium.launch({headless:true}),out=process.env.DECISION_OUT
try{
 const page=await browser.newPage({baseURL:process.env.DECISION_URL,viewport:{width:1440,height:1100}})
 await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort())
 const errors=[];page.on('pageerror',e=>errors.push(e.message))
 await page.goto('/')
 await page.getByLabel('Inspect candle (UTC)',{exact:true}).selectOption({label:'2026-11-09 14:34 UTC'})
 const ask=page.getByRole('region',{name:'Ask about chart',exact:true}),results=[]
 const api=async(path,body)=>{const r=await page.request[body===undefined?'get':'post'](path,body===undefined?{}:{data:body});assert(r.ok());return r.json()}
 for(const [mode,status] of [['success','valid'],['missing','unreadable_image'],['invalid','unreadable_image'],['mismatch','snapshot_mismatch'],['blank','unreadable_image'],['unreadable','blocked_by_rules'],['insufficient','blocked_by_rules'],['contradictory','blocked_by_rules'],['malformed','malformed_answer'],['refusal','refused'],['outage','provider_error'],['stale','valid']]){
  await api('/api/visionfixture/mode',{mode:['unreadable','insufficient','contradictory','malformed','refusal','outage'].includes(mode)?mode:'success'})
  const before=await api('/api/smoke/evidence'),callCount=(await api('/api/visionfixture/calls')).length
  await ask.getByRole('button',{name:'Ask about chart',exact:true}).click()
  const button=ask.getByRole('button',{name:'Analyze frozen chart',exact:true});await expect(button).toBeVisible()
  const preview=await ask.getByRole('img',{name:'Frozen chart sent for analysis'}).getAttribute('src')
  const raw=Buffer.from(preview.split(',')[1],'base64'),digest=createHash('sha256').update(raw).digest('hex')
  // Actual live-chart selection moves; frozen preview must not change.
  if(mode==='success'){
   await page.getByLabel('Inspect candle (UTC)',{exact:true}).selectOption({label:'2026-11-09 14:33 UTC'})
   assert.equal(await ask.getByRole('img').getAttribute('src'),preview)
   await page.getByLabel('Inspect candle (UTC)',{exact:true}).selectOption({label:'2026-11-09 14:34 UTC'})
  }
  if(mode==='stale')await api('/api/smoke/control',{minute:37,second:1})
  await page.route('**/api/decisions',async route=>{
   const data=route.request().postDataJSON()
   if(mode==='missing')delete data.image
   if(mode==='invalid')data.image='data:image/png;base64,YmFk'
   if(mode==='mismatch')data.snapshot_sha256='wrong'
   if(mode==='blank')data.image=await page.evaluate(()=>{const c=document.createElement('canvas');c.width=1000;c.height=670;const ctx=c.getContext('2d');ctx.fillStyle='white';ctx.fillRect(0,0,1000,670);return c.toDataURL('image/png')})
   await route.continue({postData:JSON.stringify(data)})
  })
  const response=page.waitForResponse(r=>r.url().endsWith('/api/decisions')&&r.request().method()==='POST')
  await button.click();const decision=await (await response).json()
  await page.unroute('**/api/decisions')
  assert.equal(decision.status,status,mode);assert.equal(decision.order_created,false);assert.equal(decision.order_eligible,false)
  const review=ask.getByRole('region',{name:'Decision review',exact:true});await expect(review).toBeVisible()
  if(mode==='stale')await expect(review).toContainText('Decision context is stale')
  const calls=(await api('/api/visionfixture/calls')).slice(callCount)
  if(decision.image){
   assert.equal(decision.image.sha256,digest)
   const retrieved=await page.request.get(decision.image.url);assert.deepEqual(await retrieved.body(),raw)
   await expect(ask.getByRole('img')).toHaveAttribute('src',decision.image.url)
   assert(decision.image.captured_at);await expect(ask).toContainText(digest)
   fs.writeFileSync(out+'/'+mode+'-capture.png',raw)
  }
  const after=await api('/api/smoke/evidence');assert.deepEqual(after.ledger,before.ledger)
  assert.equal(after.orders.length,0);assert.equal(after.fills.length,0)
  await ask.screenshot({path:out+'/'+mode+'.png'})
  results.push({mode,status,decision,browser_sha256:digest,calls,ledger_before:before.ledger,ledger_after:after.ledger})
 }
 assert.deepEqual(errors,[])
 fs.writeFileSync(out+'/browser.json',JSON.stringify({provider:'controlled offline',market:'constructed',results,page_errors:errors},null,2))
}finally{await browser.close()}
