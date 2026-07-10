import json, re
from collections import defaultdict

rows=[json.loads(l) for l in open("data/jds.jsonl")]

# 技能词表:name -> (category, regex)。多词/边界匹配,尽量避免误报
S = [
 # --- AI / LLM 核心 ---
 ("LLM/大模型","AI", r"\b(LLMs?|large language models?|foundation models?|generative ai|genai)\b"),
 ("Prompt Engineering","AI", r"\bprompt(ing| engineering| design)?\b"),
 ("RAG/检索增强","AI", r"\bRAG\b|retrieval[- ]augmented"),
 ("Agents/智能体","AI", r"\bagentic\b|\bagents?\b"),
 ("Evaluation/评测","AI", r"\beval(s|uation|uations)?\b|\bbenchmark"),
 ("Fine-tuning/微调","AI", r"fine[- ]?tun"),
 ("Tool Use/Function Calling","AI", r"tool[ -]?(use|calling)|function calling"),
 ("MCP","AI", r"\bMCP\b|model context protocol"),
 ("Multimodal/多模态","AI", r"multi[- ]?modal"),
 ("Machine Learning","AI", r"\bmachine learning\b|\bML\b|\bdeep learning\b"),
 ("Model APIs","AI", r"\bAPIs?\b"),
 ("Inference/部署","AI", r"\binference\b|model (serving|deployment)|deploy"),
 # --- 数据 / 技术 ---
 ("Python","TECH", r"\bpython\b"),
 ("SQL","TECH", r"\bSQL\b"),
 ("Data Analysis/数据分析","TECH", r"data analysis|data[- ]driven|\banalytics\b"),
 ("A/B Test/实验","TECH", r"a/b test|experimentation|\bexperiments?\b"),
 ("Statistics/统计","TECH", r"\bstatistic"),
 ("Coding/Prototyping","TECH", r"\bcoding\b|prototyp|technical background|computer science"),
 ("Cloud (AWS/GCP/Azure)","TECH", r"\bAWS\b|\bGCP\b|\bAzure\b|\bcloud\b"),
 # --- PM 核心 ---
 ("Roadmap/路线图","PM", r"\broadmap"),
 ("Product Strategy/产品策略","PM", r"product strategy|product vision"),
 ("Metrics/KPI/OKR","PM", r"\bKPIs?\b|\bmetrics\b|\bOKRs?\b|success metrics"),
 ("User Research/用户研究","PM", r"user research|customer research|user interview|customer interview"),
 ("Stakeholder/干系人","PM", r"stakeholder"),
 ("Cross-functional/跨职能","PM", r"cross[- ]functional"),
 ("GTM/上市","PM", r"go[- ]to[- ]market|\bGTM\b"),
 ("Growth/增长","PM", r"\bgrowth\b"),
 # --- 领域 / 加分 ---
 ("Enterprise/B2B","DOMAIN", r"\benterprise\b|\bB2B\b"),
 ("Safety/Trust/安全","DOMAIN", r"\bsafety\b|\btrust\b|responsible ai"),
 ("Developer/API产品","DOMAIN", r"\bdeveloper\b|\bAPI product\b|\bplatform\b"),
]

def skills_in(text):
    t=text or ""
    return {name for name,cat,rx in S if re.search(rx,t,re.I)}

CAT={name:cat for name,cat,_ in S}
CATNAME={"AI":"🤖 AI/LLM","TECH":"💻 数据/技术","PM":"📋 PM核心","DOMAIN":"🏢 领域/加分"}

N=len(rows)
count=defaultdict(int)
for r in rows:
    for s in skills_in(r["body"]): count[s]+=1

def bar(pct,width=24):
    n=round(pct/100*width); return "█"*n+"·"*(width-n)

print(f"\n{'='*60}\n  AI PM 岗位能力全景  (样本: {N} 份 JD / 20 家公司)\n{'='*60}")
for cat in ["AI","TECH","PM","DOMAIN"]:
    print(f"\n{CATNAME[cat]}")
    items=[(s,count[s]) for s in count if CAT[s]==cat]
    for s,c in sorted(items,key=lambda x:-x[1]):
        pct=100*c/N
        print(f"  {s:<26}{bar(pct)} {pct:4.0f}%  ({c})")

# --- 趋势:按季度 ---
def quarter(d):
    if not d or len(d)<7: return None
    y,m=d[:4],int(d[5:7]); q=(m-1)//3+1; return f"{y}Q{q}"
buckets=defaultdict(list)
for r in rows:
    q=quarter(r["date"])
    if q: buckets[q].append(r)
qs=sorted(buckets)
# 只保留样本量>=8的季度
qs=[q for q in qs if len(buckets[q])>=8]

print(f"\n{'='*60}\n  能力要求趋势 (按季度, 各季度JD占比%)\n{'='*60}")
print("  季度样本量: "+", ".join(f"{q}={len(buckets[q])}" for q in qs))
if len(qs)>=2:
    hdr="  "+f"{'技能':<26}"+"".join(f"{q:>9}" for q in qs)+"   变化"
    print("\n"+hdr); print("  "+"-"*(len(hdr)-2))
    trend=[]
    for name,cat,rx in S:
        vals=[]
        for q in qs:
            b=buckets[q]; c=sum(1 for r in b if name in skills_in(r["body"]))
            vals.append(100*c/len(b))
        delta=vals[-1]-vals[0]
        trend.append((name,vals,delta))
    # 按最新季度占比排序展示主要技能
    for name,vals,delta in sorted(trend,key=lambda x:-x[1][-1])[:18]:
        arrow="▲" if delta>=8 else ("▼" if delta<=-8 else "–")
        line="  "+f"{name:<26}"+"".join(f"{v:8.0f}%" for v in vals)+f"  {arrow}{delta:+4.0f}"
        print(line)
    print("\n  升温最快 ▲:")
    for name,vals,delta in sorted(trend,key=lambda x:-x[2])[:5]:
        print(f"    {name:<26}{vals[0]:.0f}% → {vals[-1]:.0f}%  ({delta:+.0f})")
    print("  降温最快 ▼:")
    for name,vals,delta in sorted(trend,key=lambda x:x[2])[:5]:
        print(f"    {name:<26}{vals[0]:.0f}% → {vals[-1]:.0f}%  ({delta:+.0f})")
