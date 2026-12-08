import {chromium} from '@playwright/test'
import assert from 'node:assert/strict'
import fs from 'node:fs'

const browser=await chromium.launch({headless:true})
const out=process.env.DECISION_OUT
try {
  const page=await browser.newPage({baseURL:process.env.DECISION_URL,viewport:{width:1440,height:1100}})
  await page.route('**/*',route=>new URL(route.request().url()).hostname==='127.0.0.1'?route.continue():route.abort())
  const errors=[];page.on('pageerror',e=>errors.push(e.message))
  await page.goto(process.env.DECISION_URL)
  await page.getByLabel('Inspect candle (UTC)',{exact:true}).selectOption({label:'2026-11-09 14:34 UTC'})
  const ask=page.getByRole('region',{name:'Ask about chart',exact:true})
  const results=[]
  for (const [mode,status] of [['success','valid'],['veto','review_rejected'],['malformed','malformed_answer'],['refused','refused'],['timeout','timeout'],['failure','provider_error'],['stale','valid']]) {
    const response=await page.request.post('/api/smoke/control',{data:mode==='stale'?{provider_mode:'success',minute:37,second:1}:{provider_mode:mode}})
    assert(response.ok())
    const before=await (await page.request.get('/api/smoke/evidence')).json()
    await ask.getByRole('button',{name:'Ask about chart',exact:true}).click()
    const button=ask.getByRole('button',{name:'Analyze frozen chart',exact:true})
    await button.waitFor({state:'visible'})
    const saved=page.waitForResponse(r=>r.url().endsWith('/api/decisions')&&r.request().method()==='POST')
    await button.click()
    const decision=await (await saved).json()
    assert.equal(decision.status,status)
    const review=ask.getByRole('region',{name:'Decision review',exact:true})
    await review.waitFor({state:'visible'})
    const text=await review.innerText()
    assert(text.includes(decision.final_check.reason))
    assert(text.includes('Python recorded facts, not model-written rationale'))
    assert(text.includes('Order created: no'))
    assert.equal(decision.order_created,false)
    assert.equal(decision.order_eligible,false) // test provenance, even on accepted buy
    if(mode==='success')assert(text.includes('PASS')&&text.includes('accept'))
    if(mode==='veto')assert(text.includes('BLOCKED')&&text.includes('reject_unsupported_signal'))
    if(mode==='stale')assert(text.includes('Decision context is stale'))
    const reread=await (await page.request.get('/api/decisions/'+decision.decision_id)).json()
    assert.deepEqual(reread,decision)
    const evidence=await (await page.request.get('/api/smoke/evidence')).json()
    assert.equal(evidence.orders.length,0);assert.equal(evidence.fills.length,0)
    assert.deepEqual(evidence.ledger,before.ledger,'All six ledger tables must remain unchanged across freeze + proposal + GET')
    await review.screenshot({path:`${out}/${mode}.png`})
    results.push({mode,status,text,decision,ledger_before:before.ledger,ledger_after:evidence.ledger})
  }
  assert.deepEqual(errors,[])
  fs.writeFileSync(`${out}/browser.json`,JSON.stringify({provider:'controlled offline',market:'constructed',results,page_errors:errors},null,2))
} finally {await browser.close()}
