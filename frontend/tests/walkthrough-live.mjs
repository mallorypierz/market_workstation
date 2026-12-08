import {chromium,expect as baseExpect} from '@playwright/test'
import fs from 'node:fs'
const expect=baseExpect.configure({timeout:90000});
const out=process.env.VIDEO_OUT;fs.mkdirSync(out,{recursive:true});
const browser=await chromium.launch({headless:true});
const ctx=await browser.newContext({viewport:{width:1440,height:1000},recordVideo:{dir:out,size:{width:1440,height:1000}}});
const page=await ctx.newPage(),video=page.video(),epoch=Date.now(),responses=[];
page.setDefaultTimeout(90000);
page.on('response',async r=>{if(r.request().method()==='POST'&&/\/messages$/.test(new URL(r.url()).pathname)){try{responses.push({path:new URL(r.url()).pathname,status:r.status(),body:await r.json()})}catch{}}});
async function caption(t){await page.evaluate(t=>{let x=document.getElementById('video-note');if(!x){x=document.createElement('div');x.id='video-note';x.style.cssText='position:fixed;bottom:0;left:0;right:0;z-index:99999;padding:16px;background:#142d43;color:white;font:20px system-ui';document.body.append(x)}x.textContent=t},t)}
try{
 await page.goto('http://127.0.0.1:5173/');
 const agent=page.getByRole('region',{name:'SDK chart assistant and watchlist'});
 await agent.getByRole('button',{name:'Prepare offline practice charts'}).click();
 await expect(agent.getByLabel('Practice ticker',{exact:true})).toBeVisible();
 async function ask(q,assess=false){await agent.getByLabel('Question for chart assistant').fill(q);await agent.getByLabel('Request a new chart assessment (uses API)').setChecked(assess);await agent.getByRole('button',{name:'Send to chart assistant'}).click();await expect(agent.getByRole('button',{name:'Send to chart assistant'})).toBeEnabled();console.log('reply',q)}
 await ask('In two short sentences, what does WAIT mean here?');
 await ask('Assess this chart. Give a short explanation, including whether this practice chart can place an order.',true);
 await expect(agent.getByRole('region',{name:'Agent chart result'})).toBeVisible();
 const chat=page.getByRole('region',{name:'Recorded decision text chat'});
 await chat.getByRole('button',{name:'Refresh chat context / new conversation'}).click();
 await expect(chat).toContainText('Ready for a question or follow-up');
 for(const q of ['In two sentences, what was proposed and did it actually fill?','In two sentences, did this change my paper account? Explain missing account data honestly.']){
  await chat.getByLabel('Question or follow-up').fill(q);await chat.getByRole('button',{name:'Send question',exact:true}).click();await expect(chat).toContainText('Ready for a question or follow-up');
 }
 await expect(chat.getByLabel('Chat transcript')).toContainText('AI explanation');
 const voice=page.getByRole('region',{name:'Decision voice conversation'});await voice.getByRole('button',{name:'Refresh saved decisions'}).click();
 await expect(voice).toContainText('Context');
 const start=(Date.now()-epoch)/1000;
 await chat.getByLabel('Chat transcript').scrollIntoViewIfNeeded();await caption('CUT • Real OpenAI replies, recorded just before this segment. Frozen practice evidence; question + same-conversation follow-up.');await page.waitForTimeout(10000);
 await agent.locator('.exchange').first().scrollIntoViewIfNeeded();await caption('Read-only SDK chart chat history. Rules tool + image assessment; no trading tools. Constructed practice market data.');await page.waitForTimeout(7000);
 await agent.getByRole('region',{name:'Agent chart result'}).scrollIntoViewIfNeeded();await caption('Actual frozen PNG + live analyst/reviewer result, linked to capture/snapshot IDs. Python owns exact numbers and eligibility.');await page.waitForTimeout(8000);
 await voice.scrollIntoViewIfNeeded();await caption('Voice interface + saved decision context. Silent walkthrough requested: no spoken exchange shown; audible verification remains pending.');await page.waitForTimeout(9000);
 await caption('Process: reused prompts 10–14; added bounded SDK tools; browser/SQLite and failure checks. Details in report + evidence. All trades simulated.');await page.waitForTimeout(4000);
 fs.writeFileSync(out+'/live.json',JSON.stringify({recorded_at:new Date().toISOString(),responses,chat:await chat.innerText(),voice:await voice.innerText(),agent:await agent.innerText(),audio:false,voice_session_started:false,start,duration:38},null,2));
 await ctx.close();await video.saveAs(out+'/live-source.webm');
}catch(e){fs.writeFileSync(out+'/failure.json',JSON.stringify({error:String(e),responses},null,2));throw e}finally{await browser.close()}
