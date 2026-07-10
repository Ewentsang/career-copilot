#!/usr/bin/env python3
# 用 DeepSeek (OpenAI兼容) 把每份JD抽成统一技能。结果缓存,可断点续跑。
import json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

# 项目根目录(本文件在 src/pipeline/ 下,向上三级)
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA=os.path.join(ROOT,"data")

# --- 读 key: 优先 .deepseek_key 文件, 其次环境变量 ---
KEY=""
kf=os.path.join(ROOT,".deepseek_key")
if os.path.exists(kf): KEY=open(kf).read().strip()
KEY=KEY or os.environ.get("DEEPSEEK_API_KEY","")
if not KEY:
    print("!! 没找到 key。请: echo 'sk-xxx' > career-copilot/.deepseek_key"); sys.exit(1)

# --- 统一技能表(canonical);模型只能从这里选,保证中英可比 ---
TAXONOMY=[
 "LLM/大模型","Prompt Engineering","RAG/检索增强","AI Agents/智能体","Model Evaluation/评测",
 "Fine-tuning/微调","Tool Use & Function Calling","MCP","Multimodal/多模态","Machine Learning/机器学习",
 "Model API/API产品","Data Analysis/数据分析","SQL","Python","A/B Testing/实验",
 "Statistics/统计","Coding/编程能力","Cloud/云","Roadmap/产品规划","Product Strategy/产品战略",
 "Metrics & KPI/指标","User Research/用户研究","Stakeholder Mgmt/干系人管理","Cross-functional/跨职能协作",
 "Go-to-Market/GTM","Growth/增长","Enterprise/B2B","AI Safety/Trust/安全可信","Developer/Platform产品",
 "Data Pipeline/数据工程",
]
SYS=("你是招聘JD分析器。给你一份产品经理岗位JD(可能中文或英文),"
 "从下面固定技能表里选出该JD**明确要求或强烈暗示**的技能,只返回JSON。\n"
 "技能表:\n"+ "\n".join(f"- {s}" for s in TAXONOMY) +
 '\n\n严格输出JSON: {"skills":["技能原文",...],"seniority":"junior|mid|senior|lead","years":"如3+"}'
 "。skills里必须用技能表中的**原文字符串**,不要新造。没有就给空数组。")

def call(body_text):
    payload=json.dumps({
        "model":"deepseek-chat","temperature":0,
        "response_format":{"type":"json_object"},
        "messages":[{"role":"system","content":SYS},
                    {"role":"user","content":body_text[:4000]}]
    },ensure_ascii=False)
    for _ in range(4):
        p=subprocess.run(["curl","-s","--max-time","90","https://api.deepseek.com/chat/completions",
            "-H","Content-Type: application/json","-H",f"Authorization: Bearer {KEY}",
            "--data-binary","@-"],input=payload.encode(),capture_output=True)
        if p.returncode==0 and p.stdout:
            try:
                j=json.loads(p.stdout)
                return json.loads(j["choices"][0]["message"]["content"])
            except Exception: pass
        time.sleep(2)
    return None

CACHE=os.path.join(DATA,"skills_cache.jsonl")
done={}
if os.path.exists(CACHE):
    for l in open(CACHE):
        try: r=json.loads(l); done[r["_key"]]=r
        except: pass

rows=[json.loads(l) for l in open(os.path.join(DATA,"all_jds.jsonl")) if l.strip()]
todo=[r for r in rows if (r["company"]+"|"+r["title"]+"|"+r.get("date","")) not in done]
print(f"总 {len(rows)} 份, 已缓存 {len(done)}, 待抽取 {len(todo)}")

valid=set(TAXONOMY)
fout=open(CACHE,"a")
lock_n=[0]
def work(r):
    key=r["company"]+"|"+r["title"]+"|"+r.get("date","")
    res=call(r.get("body","") or r["title"])
    skills=[s for s in (res or {}).get("skills",[]) if s in valid]
    out=dict(_key=key,company=r["company"],title=r["title"],date=r.get("date",""),
             skills=skills,seniority=(res or {}).get("seniority",""),years=(res or {}).get("years",""))
    return out

with ThreadPoolExecutor(max_workers=8) as ex:
    for out in ex.map(work,todo):
        fout.write(json.dumps(out,ensure_ascii=False)+"\n"); fout.flush()
        lock_n[0]+=1
        if lock_n[0]%20==0: print(f"  ...{lock_n[0]}/{len(todo)}")
fout.close()
print(f"完成。技能缓存 -> {CACHE}")
