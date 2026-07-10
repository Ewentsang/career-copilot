import { chromium } from 'playwright-core';
import { writeFileSync } from 'fs';
const browser = await chromium.launch({ channel:'chrome', headless:true });
const ctx = await browser.newContext({ locale:'zh-CN' });
const page = await ctx.newPage();
let moduleBody=null, fullUrl=null;
page.on('response', async r=>{
  if(r.url().includes('/website/jobs/module')){ fullUrl=r.url(); try{ moduleBody=await r.json(); }catch{} }
});
await page.goto('https://app.mokahr.com/social-recruitment/high-flyer/140576#/',{waitUntil:'networkidle',timeout:45000}).catch(e=>console.error(e.message));
await page.waitForTimeout(5000);
if(moduleBody){
  writeFileSync('/tmp/moka_module.json', JSON.stringify(moduleBody));
  console.error('URL:', fullUrl);
  console.error('顶层keys:', Object.keys(moduleBody));
  const d=moduleBody.data||moduleBody;
  console.error('data keys:', Object.keys(d));
  // 递归找职位数组
  const find=(o,path='')=>{ 
    if(Array.isArray(o)&&o.length&&typeof o[0]==='object'){ const k=Object.keys(o[0]);
      if(k.some(x=>/name|title|jobId/i.test(x))){ console.error(`\n数组 ${path} (${o.length}项) 字段:`,k.join(','));
        console.error('首项:', JSON.stringify(o[0]).slice(0,600)); } }
    else if(o&&typeof o==='object'){ for(const k in o) find(o[k],path+'.'+k); } };
  find(d);
} else console.error('没拿到 module 响应');
await browser.close();
