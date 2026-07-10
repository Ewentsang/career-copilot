import { chromium } from 'playwright-core';
import { writeFileSync, mkdirSync } from 'fs';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';
const RAW = join(dirname(fileURLToPath(import.meta.url)), '..', '..', 'data', 'raw');
mkdirSync(RAW, { recursive: true });

const sites = [
  ['阿里云',   'https://careers.aliyun.com/off-campus/position-list'],
  ['通义千问', 'https://careers-tongyi.alibaba.com/off-campus/position-list'],
  ['阿里国际', 'https://aidc-jobs.alibaba.com/off-campus/position-list'],
  ['阿里控股', 'https://talent-holding.alibaba.com/off-campus/position-list'],
];
const browser = await chromium.launch({ channel:'chrome', headless:true });
const all = [];

for (const [name, url] of sites) {
  const ctx = await browser.newContext({ locale:'zh-CN' });
  const page = await ctx.newPage();
  const byId = new Map(); let dk=false;
  page.on('response', async r=>{
    if(!r.url().includes('/position/search')) return;
    try{ const j=await r.json();
      const list = j?.content?.datas || j?.data?.datas || j?.data?.list || j?.datas || [];
      for(const p of (Array.isArray(list)?list:[])) byId.set(p.id||p.code, p);
      if(!dk && list && list[0]){ console.error(`[${name}] 字段:`, Object.keys(list[0]).slice(0,12).join(',')); dk=true; }
    }catch{}
  });
  try{
    await page.goto(url,{waitUntil:'domcontentloaded',timeout:40000});
    await page.waitForTimeout(3500);
    const box=page.locator('input').first();
    if(await box.count()){ await box.fill('产品经理').catch(()=>{}); await box.press('Enter').catch(()=>{}); await page.waitForTimeout(3000);}
  }catch(e){ console.error(`[${name}] ${e.message.slice(0,50)}`); }
  for(let i=0;i<20;i++){ const b=byId.size;
    const nx=page.locator('.next:not(.disabled), li[title="下一页"], [class*="pagination"] [class*="next"]').first();
    if(!(await nx.count())) break;
    const cls=(await nx.getAttribute('class').catch(()=>''))||'';
    if(cls.includes('disabled')) break;
    await nx.click().catch(()=>{}); await page.waitForTimeout(1800);
    if(byId.size===b) break;
  }
  let cnt=0;
  for(const p of byId.values()){
    const title=p.name||p.title||p.positionName||'';
    if(!/产品经理|产品专家/.test(title)) continue;
    const loc=Array.isArray(p.workLocations)?p.workLocations.join('/'):(p.workLocation||p.city||'');
    const body=('职责:\n'+(p.description||'')+'\n\n要求:\n'+(p.requirement||'')).trim();
    all.push({company:name,title,body,date:(p.modifyTime||p.publishTime||'').toString().slice(0,10),location:loc,url:p.positionUrl||''});
    cnt++;
  }
  console.error(`[${name}] 捕获 ${byId.size} 岗, 产品经理 ${cnt} 份`);
  await ctx.close();
}
writeFileSync(join(RAW,'jds_ali_groups.jsonl'), all.map(r=>JSON.stringify(r)).join('\n'));
console.error(`\n合计新增 ${all.length} 份 -> data/jds_ali_groups.jsonl`);
all.slice(0,10).forEach(r=>console.error('   '+r.company+' | '+r.title+' | '+r.location+' | '+r.date));
await browser.close();
