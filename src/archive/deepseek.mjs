import { chromium } from 'playwright-core';
import { writeFileSync } from 'fs';
const browser = await chromium.launch({ channel:'chrome', headless:true });
const ctx = await browser.newContext({ locale:'zh-CN' });
const page = await ctx.newPage();
const jobs = new Map(); let dk=false;
page.on('response', async r=>{
  const ct=(r.headers()['content-type']||''); if(!ct.includes('json')) return;
  try{ const j=await r.json(); const s=JSON.stringify(j);
    if(!/jobList|postList|jobs|positions|title|name/i.test(s)) return;
    // Moka 常见: data.jobList / data.list / jobList
    const cand = j?.data?.jobList || j?.data?.list || j?.jobList || j?.data?.jobs || j?.data?.posts || [];
    const list = Array.isArray(cand)?cand:[];
    if(list.length){ for(const p of list) jobs.set(p.id||p.jobId||p.code||JSON.stringify(p).slice(0,40), p);
      if(!dk){ console.error('[DeepSeek] 接口:', r.url().split('?')[0]); console.error('[DeepSeek] 字段:', Object.keys(list[0]).join(',')); dk=true; } }
  }catch{}
});
try{
  await page.goto('https://app.mokahr.com/social-recruitment/high-flyer/140576#/',{waitUntil:'domcontentloaded',timeout:45000});
  await page.waitForTimeout(5000);
  // 搜索产品经理
  const box=page.locator('input').first();
  if(await box.count()){ await box.fill('产品').catch(()=>{}); await box.press('Enter').catch(()=>{}); await page.waitForTimeout(3000);}
  // 滚动加载
  for(let i=0;i<8;i++){ await page.mouse.wheel(0,3000); await page.waitForTimeout(1200);}
}catch(e){console.error('[DeepSeek]',e.message.slice(0,60));}
console.error(`[DeepSeek] 捕获 ${jobs.size} 岗`);
const rows=[];
for(const p of jobs.values()){
  const title=p.name||p.title||p.jobName||'';
  if(!/产品经理|产品专家/.test(title)) continue;
  const body=(p.description||p.requirement||p.jobDescription||p.content||'').toString();
  rows.push({company:'DeepSeek',title,body,date:(p.updatedAt||p.publishTime||'').toString().slice(0,10),location:(p.cityName||p.city||p.location||''),url:''});
}
// 若列表项无正文,打印一条看结构
if(jobs.size && !rows.some(r=>r.body)){ console.error('[DeepSeek] 样例原始记录:', JSON.stringify([...jobs.values()][0]).slice(0,500)); }
writeFileSync('data/jds_deepseek.jsonl', rows.map(r=>JSON.stringify(r)).join('\n'));
console.error(`[DeepSeek] 产品经理 ${rows.length} 份`);
rows.slice(0,8).forEach(r=>console.error('   '+r.title+' | '+r.location+' | '+r.date+' | 正文'+r.body.length+'字'));
await browser.close();
