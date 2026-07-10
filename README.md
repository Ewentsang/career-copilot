# AI PM Career Copilot

帮 AI 产品经理看清市场要什么能力、自己差在哪、该怎么补。
不是"帮你找工作",而是"帮你成为市场需要的人"。

当前已完成 **数据采集 + 能力全景 + 趋势 + 岗位筛选**;简历匹配与学习路线在规划中(见 `docs/PRD.md`)。

---

## 目录结构

```
career-copilot/
├── README.md              本文件
├── docs/
│   └── PRD.md              产品需求文档(愿景 / 功能 / 路线图)
├── src/
│   ├── collectors/         采集器:各招聘源 -> data/raw/*.jsonl
│   │   ├── probe_ats.py      探测公司挂在哪个 ATS(Greenhouse/Ashby/Lever)
│   │   ├── overseas_ats.py   16 家外企(标准 ATS 接口)
│   │   ├── tencent.py        腾讯(公开 GET API)
│   │   ├── bytedance.mjs     字节(Playwright 拦截接口响应)
│   │   ├── feishu.mjs        智谱 / MiniMax(飞书招聘,Playwright)
│   │   └── alibaba.mjs       阿里云 / 通义 / 国际 / 控股(Playwright)
│   ├── pipeline/           处理流水线
│   │   ├── merge.py          合并 raw/ + 日期归一化 + 去重 -> all_jds.jsonl
│   │   ├── extract.py        DeepSeek 把每份 JD 抽成统一技能 -> skills_cache.jsonl
│   │   ├── analyze.py        能力全景 + 国内vs海外 + 趋势 + 级别分布
│   │   ├── trend.py          仅最近12月首发的趋势(剔除常开老岗)
│   │   └── filter_roles.py   按经验年限筛岗(如社招1-3年)-> outputs/
│   └── archive/            探路/被取代的脚本(DeepSeek Moka、Kimi、词典版分析等)
└── data/
    ├── raw/                各来源原始 JD(每源一个 jsonl)
    ├── all_jds.jsonl       合并去重后的总数据集
    ├── skills_cache.jsonl  每份 JD 的统一技能(带缓存,断点续跑)
    └── outputs/            筛选/分析导出(csv 等)
```

## 运行方式

所有脚本从**项目根目录**运行(路径已按根目录定位,放哪跑都行)。

```bash
# 0) 一次性:装 Playwright(用系统 Chrome,不下载 Chromium)
PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1 npm i
# 放 DeepSeek key(用于技能抽取)
echo 'sk-xxx' > .deepseek_key

# 1) 采集(按需跑;产物落到 data/raw/)
python3 src/collectors/overseas_ats.py
python3 src/collectors/tencent.py
node    src/collectors/bytedance.mjs
node    src/collectors/feishu.mjs
node    src/collectors/alibaba.mjs

# 2) 合并 -> 抽技能 -> 分析
python3 src/pipeline/merge.py
python3 src/pipeline/extract.py      # 调 DeepSeek,已抽过的会跳过
python3 src/pipeline/analyze.py      # 能力全景 / 中外对比 / 趋势
python3 src/pipeline/trend.py        # 干净版趋势(仅最近12月)
python3 src/pipeline/filter_roles.py # 社招1-3年岗位清单
python3 src/pipeline/match.py        # 你 vs 岗位的匹配 + 缺口

# 3) 网页 Demo(超级马里奥风格)
python3 src/pipeline/export_web.py   # 生成 web/data/*.json(含假人匹配)
python3 api/server.py                # 零依赖后端,打开 http://localhost:8000
#   PORT=8080 python3 api/server.py  # 换端口
```

## 网页 Demo

- 前端:`web/`(原生 HTML/CSS/JS + ECharts,超级马里奥像素风,无需构建)
- 后端:`api/server.py`(Python 标准库,零依赖;托管静态页 + `/api/match`)
- 6 段故事线:Hero → 能力全景 → 国内vs海外 → 趋势 → 岗位榜 → 【交互】贴简历测匹配
- 匹配交互调 DeepSeek 抽技能(key 在服务端,限输入长度、不存储)
- 默认展示示例人物"马里奥同学";访客可粘贴自己简历实时分析
- 部署:整个目录丢到 Render / Railway,启动命令 `python3 api/server.py`(设 `DEEPSEEK_API_KEY` 环境变量)

## 数据现状

- **428 份** PM / AI PM JD,23+ 家公司(国内 290 / 海外 138)
- 采集手段:标准 ATS 接口、公开 API、Playwright 拦截(字节/飞书/阿里)
- 未覆盖:DeepSeek(Moka + necromancer 序列化)、Kimi(纯 SPA)——性价比低,暂放

## 关键结论(截至当前数据)

- AI PM 本质仍是 PM:跨职能协作 91%、产品战略 74%、用户研究 67% 碾压所有 AI 技能
- **国内 vs 海外分野明显**:国内更看重 AI 硬技能(LLM/多模态/Prompt),海外更看重协作与商业化(干系人管理/GTM/Roadmap)
- 趋势(去噪后):数据分析 / 指标 / A/B实验 / Enterprise 升温;AI 硬技能趋稳,渐成标配
- 该市场几乎不招初级:428 份里 senior 占多数,海外 1-3 年岗仅 2 个
