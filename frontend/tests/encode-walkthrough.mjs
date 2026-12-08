import {chromium} from '@playwright/test'
import fs from 'node:fs'
import http from 'node:http'
const a='test-results/walkthrough/20261208T064213-79140/roundtrip',b='test-results/walkthrough-live-final',out='docs/evidence/user-walkthrough';
const starts=[JSON.parse(fs.readFileSync(a+'/clip.json')).start,JSON.parse(fs.readFileSync(b+'/live.json')).start];
const sources=['test-results/walkthrough-encode/0-final.webm','test-results/walkthrough-encode/1.webm'];
const server=http.createServer((req,res)=>{const i=Number(req.url.slice(1));if(req.url==='/'||![0,1].includes(i)){res.setHeader('Content-Type','text/html');return res.end('<html><body></body></html>')}res.setHeader('Content-Type','video/webm');res.end(fs.readFileSync(sources[i]))});
await new Promise(r=>server.listen(0,'127.0.0.1',r));const port=server.address().port;
const browser=await chromium.launch({headless:true});
try{const page=await browser.newPage();await page.goto(`http://127.0.0.1:${port}/`);
 const result=await page.evaluate(async starts=>{
  const videos=await Promise.all(starts.map(async(start,i)=>{const v=document.createElement('video');v.muted=true;v.src='/'+i;await new Promise((r,j)=>{v.onloadedmetadata=r;v.onerror=j});if(v.readyState<2)await new Promise(r=>v.onloadeddata=r);return v}));
  const canvas=document.createElement('canvas');canvas.width=1440;canvas.height=1000;document.body.append(canvas);const ctx=canvas.getContext('2d');ctx.drawImage(videos[0],0,0);
  const stream=canvas.captureStream(25),rec=new MediaRecorder(stream,{mimeType:'video/webm;codecs=vp9',videoBitsPerSecond:5000000}),chunks=[];rec.ondataavailable=e=>chunks.push(e.data);
  const ended=new Promise(r=>rec.onstop=r);await videos[0].play();rec.start();const start=performance.now();let selected=0;
  await new Promise(resolve=>{function draw(){const elapsed=performance.now()-start;if(elapsed>=58000){rec.stop();resolve();return}if(elapsed>=20000&&selected===0){selected=1;videos[0].pause();videos[1].play()}ctx.drawImage(videos[selected],0,0);requestAnimationFrame(draw)}draw()});await ended;
  videos.forEach(v=>v.pause());stream.getTracks().forEach(t=>t.stop());const blob=new Blob(chunks,{type:'video/webm'});const data=await new Promise(r=>{const reader=new FileReader();reader.onload=()=>r(reader.result);reader.readAsDataURL(blob)});return{data,elapsed:performance.now()-start,audioTracks:stream.getAudioTracks().length};
 },starts);
 fs.writeFileSync(out+'/user-walkthrough-source.webm',Buffer.from(result.data.split(',')[1],'base64'));
 fs.writeFileSync(out+'/encoding.json',JSON.stringify({starts,sources,segment_durations:[20,38],elapsed_ms:result.elapsed,audio_tracks:result.audioTracks,method:'browser canvas re-recording of original actual application video segments, normal speed; no invented frames'},null,2));
 for(const [src,name]of [[a+'/browser.json','controlled-browser.json'],[a+'/../result.json','controlled-result.json'],[b+'/live.json','live-browser.json']])fs.copyFileSync(src,out+'/'+name);
 console.log('encoded',result.elapsed)
}finally{await browser.close();server.close()}
