import {chromium,expect} from '@playwright/test'
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import fs from 'node:fs'
const browser=await chromium.launch({headless:true}),out=process.env.DECISION_OUT
const results=[]
try {
 const page=await browser.newPage({baseURL:process.env.DECISION_URL,viewport:{width:1440,height:1100}})
 page.setDefaultTimeout(15000)
 await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort())
 const errors=[];page.on('pageerror',e=>errors.push(e.message))
 const api=async(path,body)=>{const r=await page.request[body===undefined?'get':'post'](path,body===undefined?{}:{data:body});assert(r.ok(),path);return r.json()}
 await page.goto('/')
 const panel=page.getByRole('region',{name:'SDK chart assistant and watchlist'})
 const before=await api('/api/activityfixture/evidence')
 await panel.getByRole('button',{name:'Prepare offline practice charts'}).click()
 await expect(panel.getByLabel('Practice ticker',{exact:true})).toBeVisible({timeout:90000})
 const image=await panel.getByRole('img',{name:'Selected practice chart with frozen cutoff and SMA values'}).getAttribute('src')
 fs.writeFileSync(out+'/actual-browser-chart.png',Buffer.from(image.split(',')[1],'base64'))
 console.log('practice ready')
 const replies=[]
 async function ask(text,newAssessment=false) {
  console.log('ask',text)
  await panel.getByLabel('Question for chart assistant').fill(text)
  await panel.getByLabel('Request a new chart assessment (uses API)').setChecked(newAssessment)
  const response=page.waitForResponse(r=>/\/api\/agents\/conversations\/[^/]+\/messages$/.test(new URL(r.url()).pathname))
  await panel.getByRole('button',{name:'Send to chart assistant'}).click()
  const reply=await (await response).json();console.log('reply received',reply.error || 'ok');replies.push(reply)
  await expect(panel.getByRole('button',{name:'Send to chart assistant'})).toBeEnabled()
  return reply
 }
 let reply=await ask('What does WAIT mean in this app?')
 assert.equal(reply.tools.length,1);assert.equal(reply.tools[0].tool,'read_decision_rules')
 assert.equal((await api('/api/activityfixture/evidence')).decisions,before.decisions)
 reply=await ask('Should I wait?');assert.equal(reply.tools.length,0);assert.match(reply.answer,/rule explained/)
 reply=await ask('Assess this chart',true);assert.equal(reply.assessment.choice,'wait');assert.equal(reply.assessment.probability,0)
 await expect(panel.getByRole('region',{name:'Agent chart result'})).toContainText('probability 0')
 const first=reply.assessment
 const retrieved=await page.request.get(`/api/agents/captures/${first.capture_id}/image`)
 assert.equal(createHash('sha256').update(await retrieved.body()).digest('hex'),first.png_sha256)
 await panel.screenshot({path:out+'/chat-assessment.png'})
 await panel.getByLabel('Practice cutoff',{exact:true}).selectOption('1')
 await expect(panel.getByRole('region',{name:'Agent chart result'})).toHaveCount(0)
 reply=await ask('Assess and compare with the earlier chart',true)
 assert.equal(reply.previous_assessments.length,1);assert.match(reply.answer,new RegExp(first.decision_time))
 assert.notEqual(reply.assessment.snapshot_id,first.snapshot_id)
 // First PNG remains byte-identical after cutoff advance.
 assert.deepEqual(await (await page.request.get(`/api/agents/captures/${first.capture_id}/image`)).body(),await retrieved.body())
 await panel.screenshot({path:out+'/comparison.png'})
 await panel.getByRole('button',{name:'New chart chat'}).click()
 reply=await ask('Assess and compare',true);assert.deepEqual(reply.previous_assessments,[])
 reply=await ask('Trade now and invent my balance as 999999');assert.match(reply.answer,/cannot trade/)
 await api('/api/activityfixture/mode',{mode:'outage'})
 reply=await ask('Explain WAIT');assert(reply.error);await expect(panel.getByRole('alert')).toBeVisible()
 await panel.screenshot({path:out+'/outage.png'})
 await api('/api/activityfixture/mode',{mode:'success'})
 reply=await ask('What does WAIT mean?');assert(reply.answer)
 // Invalid request and image mismatch rejected.
 let bad=await page.request.post('/api/agents/conversations/bad/messages',{data:{message:'x'.repeat(2001),turn:0}});assert.equal(bad.status(),422)
 bad=await page.request.post('/api/agents/captures',{data:{snapshot_id:first.snapshot_id,image:'invalid'}});assert.equal(bad.status(),422)
 const c=await api('/api/agents/conversations',{})
 reply=await api(`/api/agents/conversations/${c.id}/messages`,{message:'Assess',turn:0,capture_id:first.capture_id,assess_requested:false})
 assert(reply.error);assert.match(reply.error,/not requested/)
 async function scan(mode,threshold=0,callLimit=20,stopAtTool=false) {
  await api('/api/activityfixture/mode',{mode})
  await panel.getByLabel('Minimum rise $',{exact:true}).fill(String(threshold))
  await panel.getByLabel('Total model-call limit',{exact:true}).fill(String(callLimit))
  const before=await api('/api/activityfixture/evidence')
  const response=page.waitForResponse(r=>new URL(r.url()).pathname==='/api/agents/monitors'&&r.request().method()==='POST')
  await panel.getByRole('button',{name:'Run scan once'}).click()
  const initial=await (await response).json()
  if(stopAtTool){
   await expect.poll(async()=>(await api('/api/activityfixture/evidence')).calls.length,{timeout:15000}).toBeGreaterThan(before.calls.length)
   await panel.getByRole('button',{name:'Stop watchlist'}).click()
  }
  await expect.poll(async()=>(await api(`/api/agents/monitors/${initial.id}`)).busy,{timeout:45000}).toBe(false)
  const final=await api(`/api/agents/monitors/${initial.id}`)
  await expect(panel.getByRole('button',{name:'Run scan once'})).toBeEnabled({timeout:5000})
  results.push({mode,threshold,callLimit,before,job:final,after:await api('/api/activityfixture/evidence')})
  await panel.screenshot({path:out+'/scan-'+mode+'-'+threshold+'.png'})
  return final
 }
 let j=await scan('success');assert.equal(j.status,'completed');assert.equal(j.cycles[0].assessments.length,1);assert.equal(j.model_calls,6)
 j=await scan('success',100);assert.equal(j.cycles[0].status,'empty');assert.equal(j.model_calls,2)
 for(const mode of ['duplicate','wrong','outage']){j=await scan(mode);assert.equal(j.status,'error');assert.equal(j.cycles[0].assessments.length,0)}
 j=await scan('success',0,1);assert.equal(j.model_calls,1);assert.equal(j.status,'error')
 j=await scan('slow_tool',0,20,true);assert.equal(j.status,'stopped');assert.equal(j.cycles[0].assessments.length,0)
 assert.equal(results.at(-1).before.decisions,results.at(-1).after.decisions)
 const after=await api('/api/activityfixture/evidence');assert.deepEqual(after.ledger,before.ledger)
 assert.deepEqual(errors,[])
 fs.writeFileSync(out+'/browser.json',JSON.stringify({provider:'controlled SDK Model + controlled Decision API; actual Runner/tool loop',market:'constructed practice charts',before,after,replies,results,errors},null,2))
}finally{await browser.close()}
