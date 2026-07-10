import { chromium } from 'playwright-core';

const sites = [
  ['智谱',    'https://zhipu-ai.jobs.feishu.cn/index/position/'],
  ['MiniMax', 'https://vrfi1sk8a0.jobs.feishu.cn/index/position/'],
  ['阿里',    'https://talent.taotian.com/off-campus/position-list'],
  ['DeepSeek','https://www.deepseek.com/careers'],
  ['Kimi',    'https://careers.kimi.com/'],
];

const browser = await chromium.launch({ channel:'chrome', headless:true });
for (const [name,url] of sites) {
  const ctx = await browser.newContext({ locale:'zh-CN' });
  const page = await ctx.newPage();
  const hits = [];
  page.on('response', async (resp) => {
    const u = resp.url();
    const ct = (resp.headers()['content-type']||'');
    if (!ct.includes('json')) return;
    try {
      const j = await resp.json();
      const s = JSON.stringify(j);
      if (/job|position|post|title|recruit/i.test(s) && s.length > 300) {
        hits.push([u.split('?')[0], s.length]);
      }
    } catch {}
  });
  try {
    await page.goto(url, { waitUntil:'domcontentloaded', timeout:40000 });
    await page.waitForTimeout(6000);
  } catch(e){ console.error(`[${name}] goto失败: ${e.message.slice(0,60)}`); }
  console.error(`\n=== ${name} (${url}) ===`);
  const uniq = [...new Map(hits.map(h=>[h[0],h[1]])).entries()];
  if (!uniq.length) console.error('  未捕获到疑似职位JSON');
  uniq.forEach(([u,sz])=>console.error(`  ${sz}B  ${u}`));
  await ctx.close();
}
await browser.close();
