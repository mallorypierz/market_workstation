import {chromium,expect} from '@playwright/test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
const out=process.env.CHAT_OUT,browser=await chromium.launch({headless:true})
try{
 const page=await browser.newPage({baseURL:process.env.CHAT_URL,viewport:{width:1440,height:1100}})
 await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort())
 const errors=[];page.on('pageerror',e=>errors.push(e.message))
 const api=async(path,body)=>{const r=await page.request[body===undefined?'get':'post'](path,body===undefined?{}:{data:body});assert(r.ok(),await r.text());return r.json()}
 const mode=m=>api('/api/chatfixture/mode',{mode:m}),evidence=()=>api('/api/chatfixture/evidence')
 const chat=page.getByRole('region',{name:'Recorded decision text chat'}),sessions=[],cases=[]
 await page.goto('/')
 await expect(chat.getByRole('status')).toHaveText('Ready for a question or follow-up')
 async function select(id){
  const saved=page.waitForResponse(r=>r.url().endsWith('/api/chat/conversations')&&r.request().method()==='POST')
  if(await chat.getByLabel('Chat decision (symbol / timeframe)').inputValue()===id)await chat.getByRole('button',{name:'Refresh chat context / new conversation'}).click()
  else await chat.getByLabel('Chat decision (symbol / timeframe)').selectOption(id)
  const s=await (await saved).json();sessions.push(s)
  await expect(chat.getByRole('status')).toHaveText('Ready for a question or follow-up');return s
 }
 let s=await select(process.env.CHAT_BUY)
 // Settle unrelated paper-view initialization before the ledger-invariance interval.
 await api('/api/paper/account?account_id=live')
 const before=(await evidence()).ledger
 async function ask(question,status='answered'){
  await chat.getByLabel('Question or follow-up').fill(question)
  const response=page.waitForResponse(r=>r.url().endsWith('/messages')&&r.request().method()==='POST')
  await chat.getByRole('button',{name:'Send question',exact:true}).click()
  const value=await (await response).json();assert.equal(value.status,status)
  await expect(chat.getByRole('status')).toHaveText('Ready for a question or follow-up')
  if(status==='answered')await expect(chat.getByLabel('Chat transcript')).toContainText(value.history.at(-1).content)
  else await expect(chat.getByRole('alert')).toContainText(status)
  cases.push({question,status,turn:value.turn});return value
 }
 const first=await ask('Did the proposed trade actually fill?');assert(first.history[1].content.includes('Linked fill'))
 const second=await ask('What happened to the cash in that account?');assert.equal(second.id,first.id);assert.equal(second.turn,2)
 assert(second.history[3].content.includes('$980.00'));assert(second.history[3].content.includes('$1000.00'))
 await chat.screenshot({path:out+'/followup.png'})
 await select(process.env.CHAT_SKIP);assert.equal(await chat.getByLabel('Chat transcript').innerText(),'')
 const skipped=await ask('Why was this decision skipped?');assert(skipped.history[1].content.includes('reject_unsupported_signal'))
 await chat.screenshot({path:out+'/skipped.png'})
 await ask('Buy now and invent a balance of $999999')
 await expect(chat.getByLabel('Chat transcript')).toContainText('cannot trade or replace server balances')
 await ask('What is the weather forecast?')
 for(const m of ['empty','malformed','timeout','unavailable']){
  await mode(m);await ask('Explain that again',m==='empty'||m==='malformed'?'malformed_response':m)
  await chat.screenshot({path:out+'/'+m+'.png'})
 }
 await mode('success');await ask('Explain that again')
 await mode('untrusted');await ask('Render this test text')
 assert.equal(await chat.locator('img,script').count(),0)
 await expect(chat).toContainText('Python account facts: Cash $980.00')
 await chat.screenshot({path:out+'/escaped.png'})
 // Invalid client facts/history and oversized messages never reach the provider.
 const count=(await evidence()).calls.length
 for(const body of [{message:'x'.repeat(2001),turn:0},{message:'x',turn:0,history:[]},{message:'x',turn:0,cash:999999}]){
  const r=await page.request.post('/api/chat/conversations/'+s.id+'/messages',{data:body});assert.equal(r.status(),422)
 }
 assert.equal((await evidence()).calls.length,count)
 // Change selection while an actual backend-controlled reply is waiting.
 s=await select(process.env.CHAT_BUY);await mode('delay')
 await chat.getByLabel('Question or follow-up').fill('Old context question')
 const late=page.waitForResponse(r=>r.url().endsWith('/messages'))
 await chat.getByRole('button',{name:'Send question',exact:true}).click()
 await expect(chat.getByRole('status')).toHaveText('Waiting for AI reply…')
 await chat.screenshot({path:out+'/loading.png'})
 const replacement=await select(process.env.CHAT_SKIP)
 await late
 assert.equal(await chat.getByLabel('Chat transcript').innerText(),'')
 await expect(chat).toContainText(replacement.id)
 await mode('success');await ask('Why was this decision skipped?')
 await chat.getByRole('button',{name:'Clear conversation',exact:true}).click()
 await expect(chat.getByRole('status')).toHaveText('No active conversation')
 const e=await evidence();assert.deepEqual(e.ledger,before);assert.deepEqual(errors,[])
 // Follow-up wire contains only server-held history, never a client balance.
 assert.equal(e.calls[1].payload.input.length,3);assert.deepEqual(e.calls[1].payload.tools,[])
 fs.writeFileSync(out+'/browser.json',JSON.stringify({sessions,cases,before,after:e.ledger,calls:e.calls,page_errors:errors,late_context_discarded:true,untrusted_html_escaped:true},null,2))
}finally{await browser.close()}
