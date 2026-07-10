import { chromium } from 'playwright-core';

const kw = '产品经理';
const captured = [];
const browser = await chromium.launch({ channel: 'chrome', headless: true });
const ctx = await browser.newContext({ locale: 'zh-CN' });
const page = await ctx.newPage();

page.on('response', async (resp) => {
  const u = resp.url();
  if (u.includes('/search/job/posts')) {
    try {
      const j = await resp.json();
      const posts = j?.data?.job_post_list || j?.data?.list || [];
      captured.push(...posts);
      console.error(`[捕获] ${u.split('?')[0]} -> ${posts.length} 条 (累计 ${captured.length})`);
    } catch (e) { console.error('[解析失败]', e.message); }
  }
});

const url = `https://jobs.bytedance.com/experienced/position?keywords=${encodeURIComponent(kw)}`;
console.error('打开:', url);
await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 45000 }).catch(e=>console.error('goto:',e.message));
await page.waitForTimeout(6000);

// 打印页面上可见职位标题,验证是否真渲染出内容
const titles = await page.$$eval('a, .job-title, [class*="title"]', els =>
  els.map(e=>e.textContent.trim()).filter(t=>t && t.includes('产品经理')).slice(0,8));
console.error('页面可见产品经理标题样例:', JSON.stringify(titles, null, 0));

if (captured.length) {
  const c = captured[0];
  console.error('=== API首条字段 ===', JSON.stringify(Object.keys(c)));
  console.error('=== 首条 ===', JSON.stringify({title:c.title, city:c.city_info?.name, desc:(c.description||'').slice(0,150)}));
}
console.error(`\n总计捕获 ${captured.length} 条职位`);
await browser.close();
