#!/usr/bin/env python3
"""
零依赖后端:标准库 http.server 同时托管前端静态页(web/)与 /api/match 接口。
运行:  python3 api/server.py           (默认 http://localhost:8000)
       PORT=8080 python3 api/server.py
Key:   环境变量 DEEPSEEK_API_KEY,或项目根目录 .deepseek_key 文件
"""
import json, os, re, subprocess, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB=os.path.join(ROOT,"web")
PORT=int(os.environ.get("PORT","8000"))
MAX_RESUME=8000   # 限输入长度,防烧额度

KEY=os.environ.get("DEEPSEEK_API_KEY","")
kf=os.path.join(ROOT,".deepseek_key")
if not KEY and os.path.exists(kf): KEY=open(kf).read().strip()

TAXONOMY=[
 "LLM/大模型","Prompt Engineering","RAG/检索增强","AI Agents/智能体","Model Evaluation/评测",
 "Fine-tuning/微调","Tool Use & Function Calling","MCP","Multimodal/多模态","Machine Learning/机器学习",
 "Model API/API产品","Data Analysis/数据分析","SQL","Python","A/B Testing/实验",
 "Statistics/统计","Coding/编程能力","Cloud/云","Roadmap/产品规划","Product Strategy/产品战略",
 "Metrics & KPI/指标","User Research/用户研究","Stakeholder Mgmt/干系人管理","Cross-functional/跨职能协作",
 "Go-to-Market/GTM","Growth/增长","Enterprise/B2B","AI Safety/Trust/安全可信","Developer/Platform产品",
 "Data Pipeline/数据工程",
]
VALID=set(TAXONOMY)
JOBS=json.load(open(os.path.join(WEB,"data","jobs.json")))

def extract_levels(text):
    SYS=("严格评估候选人背景。对下面技能表每一项打分:3=有明确反复的项目产出证据;"
         "2=真实动手做过(有具体项目);1=仅提及/浅接触;0=看不到证据。默认从严,证据不足给0或1。\n技能表:\n"
         + "\n".join(f"- {s}" for s in TAXONOMY)
         + '\n只返回 JSON,格式 {"levels":{"技能原文":分数,...}},只列打了1-3分的,必须用技能表原文。')
    payload=json.dumps({"model":"deepseek-chat","temperature":0,
        "response_format":{"type":"json_object"},
        "messages":[{"role":"system","content":SYS},{"role":"user","content":text[:MAX_RESUME]}]},ensure_ascii=False)
    for _ in range(3):
        p=subprocess.run(["curl","-s","--max-time","90","https://api.deepseek.com/chat/completions",
            "-H","Content-Type: application/json","-H",f"Authorization: Bearer {KEY}","--data-binary","@-"],
            input=payload.encode(),capture_output=True)
        try:
            j=json.loads(p.stdout); res=json.loads(j["choices"][0]["message"]["content"])
            return {s:int(v) for s,v in res.get("levels",{}).items() if s in VALID and int(v)>0}
        except Exception: time.sleep(2)
    raise RuntimeError("extract failed")

def do_match(levels):
    cand={s for s,v in levels.items() if v>=2}
    res=[]
    for j in JOBS:
        need=set(j["skills"])
        if not need: continue
        hit=cand&need; miss=need-cand
        res.append(dict(company=j["company"],title=j["title"],years=j["years"],
            location=j["location"],score=round(100*len(hit)/len(need)),
            nhit=len(hit),hit=sorted(hit),miss=sorted(miss)))
    res.sort(key=lambda x:(-x["score"],-x["nhit"]))
    from collections import Counter
    gap=Counter()
    for r in res:
        for m in r["miss"]: gap[m]+=1
    gaps=[dict(skill=s,count=n,pct=round(100*n/max(len(res),1))) for s,n in gap.most_common(8)]
    return res[:10],gaps

class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def _send(self,code,body,ctype="application/json; charset=utf-8"):
        b=body if isinstance(body,bytes) else body.encode()
        self.send_response(code); self.send_header("Content-Type",ctype)
        self.send_header("Content-Length",str(len(b))); self.end_headers()
        self.wfile.write(b)

    def do_POST(self):
        if urlparse(self.path).path!="/api/match":
            return self._send(404,'{"error":"not found"}')
        try:
            n=int(self.headers.get("Content-Length","0"))
            data=json.loads(self.rfile.read(n) or b"{}")
            resume=(data.get("resume") or "").strip()
            if len(resume)<20:
                return self._send(400,json.dumps({"error":"简历内容太短,多贴点吧"},ensure_ascii=False))
            if not KEY:
                return self._send(500,json.dumps({"error":"服务端未配置 DeepSeek key"},ensure_ascii=False))
            levels=extract_levels(resume)
            top,gaps=do_match(levels)
            self._send(200,json.dumps({"levels":levels,"top_matches":top,"gaps":gaps},ensure_ascii=False))
        except Exception as e:
            self._send(500,json.dumps({"error":f"分析失败: {e}"},ensure_ascii=False))

    def do_GET(self):
        path=urlparse(self.path).path
        if path=="/": path="/index.html"
        fp=os.path.normpath(os.path.join(WEB,path.lstrip("/")))
        if not fp.startswith(WEB) or not os.path.isfile(fp):
            return self._send(404,"not found","text/plain")
        ctype={".html":"text/html; charset=utf-8",".css":"text/css",".js":"application/javascript",
               ".json":"application/json; charset=utf-8",".png":"image/png",".svg":"image/svg+xml"}.get(os.path.splitext(fp)[1],"application/octet-stream")
        self._send(200,open(fp,"rb").read(),ctype)

if __name__=="__main__":
    print(f"▶ Career Copilot 运行中: http://localhost:{PORT}   (key: {'已配置' if KEY else '缺失!'})")
    ThreadingHTTPServer(("0.0.0.0",PORT),H).serve_forever()
