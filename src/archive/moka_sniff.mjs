import { chromium } from 'playwright-core';
const browser = await chromium.launch({ channel:'chrome', headless:true });
const ctx = await browser.newContext({ locale:'zh-CN' });
const page = await ctx.newPage();
const seen=[];
page.on('response', async r=>{
  const ct=(r.headers()['content-type']||''); if(!ct.includes('json')) return;
  try{ const j=await r.json(); const s=JSON.stringify(j);
    if(s.length<200) return;
    // 找包含职位名的
    const hasJob = /产品|工程师|经理|研究员|job|position/i.test(s);
    seen.push([r.url().split('?')[0], s.length, hasJob, s]);
  }catch{}
});
try{
  await page.goto('https://app.mokahr.com/social-recruitment/high-flyer/140576#/',{waitUntil:'networkidle',timeout:45000});
  await page.waitForTimeout(6000);
}catch(e){console.error(e.message.slice(0,60));}
// 打印所有json响应概览
for(const [u,sz,hasJob] of seen) console.error(`${hasJob?'★':' '} ${sz}B  ${u}`);
// 找最可能的职位响应,打印结构路径
const jobResp = seen.filter(x=>x[2]).sort((a,b)=>b[1]-a[1])[0];
if(jobResp){
  const j=JSON.parse(jobResp[3]);
  console.error('\n=== 最大含职位响应 顶层keys ===', Object.keys(j));
  const find=(o,path='')=>{ if(Array.isArray(o)&&o.length&&typeof o[0]==='object'){ const k=Object.keys(o[0]); if(k.some(x=>/name|title|job/i.test(x))){ console.error(`数组路径: ${path} (${o.length}项) 字段: ${k.join(',')}`); console.error('首项:', JSON.stringify(o[0]).slice(0,400)); } } else if(o&&typeof o==='object'){ for(const k in o) find(o[k], path+'.'+k); } };
  find(j);
}
await browser.close();
