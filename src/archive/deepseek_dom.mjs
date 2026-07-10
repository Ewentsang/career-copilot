import { chromium } from 'playwright-core';
import { writeFileSync } from 'fs';
const browser = await chromium.launch({ channel:'chrome', headless:true });
const ctx = await browser.newContext({ locale:'zh-CN' });
const page = await ctx.newPage();
await page.goto('https://app.mokahr.com/social-recruitment/high-flyer/140576#/',{waitUntil:'networkidle',timeout:45000}).catch(e=>console.error(e.message));
await page.waitForTimeout(5000);
// 尝试搜索“产品”
const box=page.locator('input[type="text"], input[placeholder*="搜索"], input').first();
if(await box.count()){ await box.fill('产品经理').catch(()=>{}); await page.waitForTimeout(3000); }
for(let i=0;i<6;i++){ await page.mouse.wheel(0,3000); await page.waitForTimeout(1000);}
// 抓职位链接(Moka职位卡通常是 a 带 job 详情)
const jobs = await page.$$eval('a', as => as.map(a=>({t:a.textContent.trim(), h:a.href}))
  .filter(x=>x.t && x.t.length<50 && /产品经理|产品专家/.test(x.t)));
const uniq=[...new Map(jobs.map(j=>[j.t+j.h,j])).values()];
console.error(`DOM里产品经理职位链接 ${uniq.length} 个:`);
uniq.slice(0,15).forEach(j=>console.error('   '+j.t+' -> '+j.h));
// 打开前几个抓正文
const rows=[];
for(const j of uniq.slice(0,12)){
  try{ const p=await ctx.newPage(); await p.goto(j.h,{waitUntil:'networkidle',timeout:30000}); await p.waitForTimeout(2500);
    const body=await p.evaluate(()=>{ const el=document.querySelector('[class*="description"], [class*="detail"], main, .job-detail')||document.body; return el.innerText.slice(0,1500);});
    rows.push({company:'DeepSeek',title:j.t,body:body.trim(),date:'',location:'',url:j.h});
    await p.close();
  }catch(e){console.error('  详情失败:',e.message.slice(0,40));}
}
writeFileSync('data/jds_deepseek.jsonl', rows.map(r=>JSON.stringify(r)).join('\n'));
console.error(`\nDeepSeek 保存 ${rows.length} 份, 平均正文 ${Math.round(rows.reduce((s,r)=>s+r.body.length,0)/(rows.length||1))} 字`);
rows.slice(0,5).forEach(r=>console.error('   '+r.title+' | 正文'+r.body.length+'字'));
await browser.close();
