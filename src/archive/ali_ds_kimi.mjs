import { chromium } from 'playwright-core';
import { writeFileSync } from 'fs';
const browser = await chromium.launch({ channel:'chrome', headless:true });

// ---------- 阿里 ----------
{
  const ctx = await browser.newContext({ locale:'zh-CN' });
  const page = await ctx.newPage();
  const byId = new Map(); let dk=false;
  page.on('response', async r=>{
    if(!r.url().includes('/position/search')) return;
    try{ const j=await r.json();
      const arr = j?.content?.datas || j?.data?.list || j?.data?.datas || j?.datas || j?.content || [];
      const list = Array.isArray(arr)?arr:(arr.datas||[]);
      for(const p of list){ byId.set(p.id||p.jobId||p.code, p); }
      if(!dk && list[0]){ console.error('[阿里] 字段:', Object.keys(list[0]).join(',')); dk=true; }
    }catch{}
  });
  try{
    await page.goto('https://talent.taotian.com/off-campus/position-list',{waitUntil:'domcontentloaded',timeout:40000});
    await page.waitForTimeout(3000);
    const box = page.locator('input').first();
    if(await box.count()){ await box.fill('产品').catch(()=>{}); await box.press('Enter').catch(()=>{}); await page.waitForTimeout(3000);}
  }catch(e){console.error('[阿里]',e.message.slice(0,60));}
  for(let i=0;i<15;i++){ const b=byId.size;
    const nx=page.locator('.next, li[title="下一页"], .atsx-pagination-next, [class*="next"]').first();
    if(!(await nx.count())) break; await nx.click().catch(()=>{}); await page.waitForTimeout(1800);
    if(byId.size===b) break; }
  console.error(`[阿里] 捕获 ${byId.size} 岗`);
  const rows=[];
  for(const p of byId.values()){
    const title=p.name||p.title||p.positionName||'';
    if(!/产品经理|产品专家/.test(title)) continue;
    const body=(p.description||p.requirement||p.content||JSON.stringify(p)).toString();
    rows.push({company:'阿里',title,body,date:(p.gmtModified||p.publishDate||'').toString().slice(0,10),location:(p.workLocation||p.city||''),url:''});
  }
  writeFileSync('data/jds_ali.jsonl', rows.map(r=>JSON.stringify(r)).join('\n'));
  console.error(`[阿里] 产品经理 ${rows.length} 份`);
  rows.slice(0,5).forEach(r=>console.error('   '+r.title+' | '+r.location+' | 正文'+r.body.length+'字'));
  await ctx.close();
}

// ---------- DeepSeek & Kimi: 看DOM ----------
for (const [name,url] of [['DeepSeek','https://www.deepseek.com/careers'],['Kimi','https://careers.kimi.com/']]){
  const ctx=await browser.newContext({locale:'zh-CN'});
  const page=await ctx.newPage();
  try{ await page.goto(url,{waitUntil:'networkidle',timeout:40000}); await page.waitForTimeout(4000);}catch(e){console.error(`[${name}]`,e.message.slice(0,50));}
  const txt = await page.evaluate(()=>document.body.innerText.slice(0,600));
  const links = await page.$$eval('a[href]', as=>as.map(a=>a.href).filter(h=>/job|position|career|recruit|detail/i.test(h)).slice(0,10));
  console.error(`\n=== ${name} 页面文本前600字 ===\n`+txt);
  console.error(`[${name}] 疑似职位链接:`, JSON.stringify(links));
  await ctx.close();
}
await browser.close();
