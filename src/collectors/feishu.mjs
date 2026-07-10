import { chromium } from 'playwright-core';
import { writeFileSync, mkdirSync } from 'fs';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';
const RAW = join(dirname(fileURLToPath(import.meta.url)), '..', '..', 'data', 'raw');
mkdirSync(RAW, { recursive: true });

const sites = [
  ['智谱',    'zhipu-ai',   'https://zhipu-ai.jobs.feishu.cn/index/position/'],
  ['MiniMax', 'vrfi1sk8a0', 'https://vrfi1sk8a0.jobs.feishu.cn/index/position/'],
];
const browser = await chromium.launch({ channel:'chrome', headless:true });

for (const [name, slug, url] of sites) {
  const ctx = await browser.newContext({ locale:'zh-CN' });
  const page = await ctx.newPage();
  const byId = new Map();
  let dumpedKeys = false;
  page.on('response', async (resp) => {
    if (!resp.url().includes('/search/job/posts')) return;
    try {
      const d = (await resp.json())?.data;
      const posts = d?.job_post_list || d?.job_posts || d?.list || [];
      for (const p of posts) byId.set(p.id || p.job_id, p);
      if (!dumpedKeys && posts[0]) { console.error(`[${name}] 字段:`, Object.keys(posts[0]).join(',')); dumpedKeys = true; }
    } catch {}
  });
  try {
    await page.goto(url, { waitUntil:'domcontentloaded', timeout:40000 });
    await page.waitForTimeout(4000);
    // 尝试搜索“产品经理”
    const box = page.locator('input[type="text"], input[placeholder*="搜索"], .atsx-input input').first();
    if (await box.count()) { await box.fill('产品经理').catch(()=>{}); await box.press('Enter').catch(()=>{}); await page.waitForTimeout(3000); }
  } catch(e){ console.error(`[${name}] ${e.message.slice(0,50)}`); }
  // 翻页
  for (let i=0;i<20;i++){
    const before = byId.size;
    const next = page.locator('li.atsx-pagination-next, .atsx-pagination-next, [title="下一页"]').first();
    if (!(await next.count())) break;
    const cls = (await next.getAttribute('class').catch(()=>''))||'';
    if (cls.includes('disabled')) break;
    await next.click().catch(()=>{});
    await page.waitForTimeout(2000);
    if (byId.size===before) break;
  }
  const dt = (ms)=> ms ? new Date(Number(ms)*(String(ms).length<=10?1000:1)).toISOString().slice(0,10) : '';
  const rows=[];
  for (const p of byId.values()){
    const title = p.title || p.name || '';
    if (!title.includes('产品经理')) continue;
    const body = ('描述:\n'+(p.description||'')+'\n\n要求:\n'+(p.requirement||'')).trim();
    rows.push({ company:name, title, body, date: dt(p.publish_time||p.create_time),
      location: (p.city_info?.name)||(p.city_list?.[0]?.name)||'', url:'' });
  }
  writeFileSync(join(RAW,`jds_${slug}.jsonl`), rows.map(r=>JSON.stringify(r)).join('\n'));
  console.error(`[${name}] 捕获 ${byId.size} 岗, 产品经理 ${rows.length} 份 -> data/jds_${slug}.jsonl`);
  rows.slice(0,6).forEach(r=>console.error(`   ${r.title} | ${r.location} | ${r.date} | 正文${r.body.length}字`));
  await ctx.close();
}
await browser.close();
