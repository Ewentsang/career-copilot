import { chromium } from 'playwright-core';
const browser = await chromium.launch({ channel:'chrome', headless:true });
for (const [name,url] of [['DeepSeek','https://www.deepseek.com/careers'],['Kimi','https://careers.kimi.com/']]){
  const ctx=await browser.newContext({locale:'zh-CN'});
  const page=await ctx.newPage();
  const apis=[];
  page.on('response',async r=>{ const ct=(r.headers()['content-type']||''); if(!ct.includes('json'))return;
    try{const s=JSON.stringify(await r.json()); if(/job|position|post|recruit|title/i.test(s)&&s.length>300) apis.push([r.url().split('?')[0],s.length]);}catch{}});
  try{
    await page.goto(url,{waitUntil:'domcontentloaded',timeout:40000});
    await page.waitForTimeout(2500);
    // 点“查看职位/加入我们/查看更多”
    const btn = page.locator('a:has-text("查看职位"), a:has-text("岗位"), button:has-text("查看职位"), a:has-text("Open"), a:has-text("职位")').first();
    if(await btn.count()){ 
      const href = await btn.getAttribute('href').catch(()=>null);
      console.error(`[${name}] 查看职位 href = ${href}`);
      await btn.click().catch(()=>{}); 
      await page.waitForTimeout(5000);
    }
    console.error(`[${name}] 当前URL: ${page.url()}`);
    const titles = await page.$$eval('*', els=>{
      const out=[]; for(const e of els){ const t=(e.childElementCount===0? e.textContent:'').trim(); if(t && /产品经理|Product Manager/i.test(t) && t.length<60) out.push(t);} return [...new Set(out)].slice(0,15);
    });
    console.error(`[${name}] 页面产品经理标题:`, JSON.stringify(titles));
  }catch(e){console.error(`[${name}]`,e.message.slice(0,60));}
  console.error(`[${name}] 疑似职位API:`, JSON.stringify([...new Map(apis).entries()]));
  await ctx.close();
}
await browser.close();
