import {chromium} from '@playwright/test'
import fs from 'node:fs'
const browser=await chromium.launch({headless:true});
try{const ctx=await browser.newContext();const page=await ctx.newPage();
const url=process.env.VIDEO_URL;
await page.setContent('<video id="v" controls width="1000"></video><button id="play">Play</button>');
await page.evaluate(url=>{const v=document.querySelector('video');v.src=url;v.muted=false;document.querySelector('button').onclick=()=>v.play()},url);
await page.waitForFunction(()=>Number.isFinite(document.querySelector('video').duration),{},{timeout:45000});await page.click('#play');
await page.waitForFunction(()=>document.querySelector('video').ended,{},{timeout:75000});
const result=await page.evaluate(()=>{const v=document.querySelector('video');return{duration:v.duration,ended:v.ended,error:v.error,muted:v.muted,width:v.videoWidth,height:v.videoHeight,decoded_frames:v.getVideoPlaybackQuality().totalVideoFrames}});
if(result.duration<30||result.duration>60||result.error)throw new Error(JSON.stringify(result));
fs.writeFileSync(process.env.VIDEO_CHECK_OUT,JSON.stringify({url,context:'fresh Chromium, no cookies/authentication',...result,audio:'No audio stream in artifact; unmuted decoding is not audible verification'},null,2)+'\n');console.log(JSON.stringify(result));
}finally{await browser.close()}
