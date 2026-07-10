import { chromium } from 'playwright-core';
import { writeFileSync, mkdirSync } from 'fs';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';
const RAW = join(dirname(fileURLToPath(import.meta.url)), '..', '..', 'data', 'raw');
mkdirSync(RAW, { recursive: true });

const kw = '产品经理';
const byId = new Map();
const browser = await chromium.launch({ channel: 'chrome', headless: true });
const ctx = await browser.newContext({ locale: 'zh-CN' });
const page = await ctx.newPage();

page.on('response', async (resp) => {
  if (!resp.url().includes('/search/job/posts')) return;
  try {
    const posts = (await resp.json())?.data?.job_post_list || [];
    for (const p of posts) byId.set(p.id, p);
  } catch {}
});

await page.goto(`https://jobs.bytedance.com/experienced/position?keywords=${encodeURIComponent(kw)}`,
  { waitUntil:'domcontentloaded', timeout:45000 });
await page.waitForTimeout(4000);

// 翻页:反复点“下一页”,直到按钮禁用或无新增
let last = -1;
for (let i = 0; i < 15; i++) {
  const before = byId.size;
  const next = page.locator('li.atsx-pagination-next, .atsx-pagination-next, [title="下一页"], button:has-text("下一页")').first();
  const cnt = await next.count();
  if (!cnt) break;
  const disabled = await next.getAttribute('aria-disabled').catch(()=>null);
  const cls = await next.getAttribute('class').catch(()=>'');
  if (disabled === 'true' || (cls||'').includes('disabled')) break;
  await next.click().catch(()=>{});
  await page.waitForTimeout(2500);
  console.error(`第${i+2}页: 累计 ${byId.size}`);
  if (byId.size === before && byId.size === last) break;
  last = before;
}

const dt = (ms) => ms ? new Date(ms).toISOString().slice(0,10) : '';
const rows = [];
for (const p of byId.values()) {
  if (!(p.title||'').includes('产品经理')) continue;
  const body = ('职责/描述:\n'+(p.description||'')+'\n\n要求:\n'+(p.requirement||'')).trim();
  rows.push({ company:'字节跳动', title:p.title, body,
    date: dt(p.publish_time), location: p.city_info?.name || '',
    url: `https://jobs.bytedance.com/experienced/position/${p.id}/detail` });
}
writeFileSync(join(RAW,'jds_bd.jsonl'), rows.map(r=>JSON.stringify(r)).join('\n'));
console.error(`\n捕获职位总数 ${byId.size}, 其中产品经理 ${rows.length} 份 -> data/jds_bd.jsonl`);
const dates = rows.map(r=>r.date).filter(Boolean).sort();
console.error(`日期范围: ${dates[0]||'?'} .. ${dates.at(-1)||'?'}`);
rows.slice(0,8).forEach(r=>console.error(`  ${r.title}  |  ${r.location}  |  ${r.date}`));
await browser.close();
