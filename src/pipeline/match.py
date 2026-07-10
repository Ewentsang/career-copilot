#!/usr/bin/env python3
# 抽取候选人技能(同一套技能表),与目标岗位(国内 AI方向 1-3年)匹配,输出排行 + 缺口。
import json, os, subprocess, re

ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA=os.path.join(ROOT,"data")
KEY=open(os.path.join(ROOT,".deepseek_key")).read().strip()

TAXONOMY=[
 "LLM/大模型","Prompt Engineering","RAG/检索增强","AI Agents/智能体","Model Evaluation/评测",
 "Fine-tuning/微调","Tool Use & Function Calling","MCP","Multimodal/多模态","Machine Learning/机器学习",
 "Model API/API产品","Data Analysis/数据分析","SQL","Python","A/B Testing/实验",
 "Statistics/统计","Coding/编程能力","Cloud/云","Roadmap/产品规划","Product Strategy/产品战略",
 "Metrics & KPI/指标","User Research/用户研究","Stakeholder Mgmt/干系人管理","Cross-functional/跨职能协作",
 "Go-to-Market/GTM","Growth/增长","Enterprise/B2B","AI Safety/Trust/安全可信","Developer/Platform产品",
 "Data Pipeline/数据工程",
]
valid=set(TAXONOMY)

def extract(text):
    SYS=("严格评估候选人背景。对下面技能表每一项打分:3=有明确、反复的项目产出证据;"
         "2=真实动手做过(有具体项目);1=仅提及/浅接触/相邻领域;0=看不到证据。"
         "**默认从严,证据不足给0或1,不要因为是AI从业者就都给高分。**\n技能表:\n"
         + "\n".join(f"- {s}" for s in TAXONOMY)
         + '\n只返回 JSON,格式 {"levels":{"技能原文":分数,...}},只列出你打了1-3分的,必须用技能表原文。')
    payload=json.dumps({"model":"deepseek-chat","temperature":0,
        "response_format":{"type":"json_object"},
        "messages":[{"role":"system","content":SYS},{"role":"user","content":text[:6000]}]},ensure_ascii=False)
    import time
    for _ in range(4):
        p=subprocess.run(["curl","-s","--max-time","90","https://api.deepseek.com/chat/completions",
            "-H","Content-Type: application/json","-H",f"Authorization: Bearer {KEY}","--data-binary","@-"],
            input=payload.encode(),capture_output=True)
        try:
            j=json.loads(p.stdout); res=json.loads(j["choices"][0]["message"]["content"])
            return {s:int(v) for s,v in res.get("levels",{}).items() if s in valid and int(v)>0}
        except Exception: time.sleep(2)
    raise RuntimeError("DeepSeek 抽取失败")

# 候选人技能(按熟练度)。匹配只认 level>=2(真动手过);level1 只算"了解"
levels=extract(open(os.path.join(DATA,"candidate.md")).read())
cand={s for s,v in levels.items() if v>=2}
strong=sorted([s for s,v in levels.items() if v==3])
working=sorted([s for s,v in levels.items() if v==2])
aware=sorted([s for s,v in levels.items() if v==1])
print("你的技能画像:")
print(f"  🟢 拿得出手(3): {', '.join(strong) or '—'}")
print(f"  🟡 做过(2):     {', '.join(working) or '—'}")
print(f"  ⚪ 仅了解(1):   {', '.join(aware) or '—'}")
print(f"  → 匹配按 {len(cand)} 项(2分及以上)计算\n")

# 目标岗:国内 AI方向 1-3年
raw={(r["company"],r["title"],r.get("date","")):r for r in (json.loads(l) for l in open(os.path.join(DATA,"all_jds.jsonl")) if l.strip())}
cache={r["_key"]:r for r in (json.loads(l) for l in open(os.path.join(DATA,"skills_cache.jsonl")) if l.strip())}
CN={"字节跳动","腾讯","智谱","阿里","MiniMax","阿里云","通义千问","阿里国际","阿里控股","DeepSeek"}
cn_num={'一':1,'两':2,'二':2,'三':3,'四':4,'五':5}
def min_years(*t):
    for s in t:
        s=str(s or "")
        m=re.search(r'(\d+)\s*[-~到至]\s*\d+\s*年',s) or re.search(r'(\d+)\s*年以上',s) or re.search(r'(\d+)\s*年',s)
        if m: return int(m.group(1))
        m=re.search(r'([一二两三四五])\s*年',s)
        if m: return cn_num.get(m.group(1))
    return None

targets=[]
for key,r in raw.items():
    if r["company"] not in CN: continue
    if re.search(r'实习|校招|校园|intern',r["title"],re.I): continue
    if not re.search(r'AI|大模型|模型|Agent|AIGC|LLM|智能|生成|多模态|Prompt',r["title"],re.I): continue
    c=cache.get(r["company"]+"|"+r["title"]+"|"+r.get("date",""),{})
    my=min_years(r.get("years",""),c.get("years",""),r.get("body","")[:400])
    sen=c.get("seniority","")
    ok = (1<=my<=3) if my is not None else (sen in ("junior","mid") and not re.search(r'资深|高级|专家|总监|senior|staff|lead',r["title"],re.I))
    if not ok: continue
    need=set(c.get("skills",[]))
    if not need: continue
    hit=cand & need; miss=need - cand
    score=len(hit)/len(need)
    targets.append((score,r["company"],r["title"],my,sorted(hit),sorted(miss),r.get("location","")))

targets.sort(key=lambda x:-x[0])
print("="*74)
print("  匹配度 Top 15 (国内 AI方向 1-3年)")
print("="*74)
for score,comp,title,my,hit,miss,loc in targets[:15]:
    print(f"\n  {score*100:3.0f}%  [{comp}] {title[:38]}  {my or '?'}年 {loc[:10]}")
    print(f"        命中: {', '.join(hit) or '—'}")
    if miss: print(f"        缺口: {', '.join(miss)}")

# 聚合缺口:目标岗里最常要求、而你没有的技能
from collections import Counter
gap=Counter()
for score,comp,title,my,hit,miss,loc in targets:
    for m in miss: gap[m]+=1
print("\n"+"="*74)
print(f"  最该补的能力 (在 {len(targets)} 个目标岗里出现最多、而你暂缺)")
print("="*74)
for s,n in gap.most_common(10):
    print(f"  {s:<28}{n} 个岗要求 ({100*n/len(targets):.0f}%)")
