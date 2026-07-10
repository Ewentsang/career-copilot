#!/usr/bin/env python3
# 合并 data/raw/ 下所有来源的 JD -> data/all_jds.jsonl
# 做两件事:1) 日期归一化(epoch时间戳 -> YYYY-MM-DD) 2) 按 公司+标题+日期 去重
import json, os, glob, datetime
from collections import Counter

ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA=os.path.join(ROOT,"data")
RAW=os.path.join(DATA,"raw")

def norm_date(d):
    d=str(d).strip()
    if not d: return ""
    if d.isdigit() and len(d)>=10:           # epoch 秒/毫秒
        ts=int(d); ts=ts/1000 if len(d)>=13 else ts
        try: return datetime.datetime.utcfromtimestamp(ts).strftime("%Y-%m-%d")
        except: return ""
    return d[:10]

rows=[]
for f in sorted(glob.glob(os.path.join(RAW,"*.jsonl"))):
    for l in open(f):
        if not l.strip(): continue
        r=json.loads(l); r["date"]=norm_date(r.get("date",""))
        rows.append(r)

seen=set(); merged=[]
for r in rows:
    k=(r.get("company"),r.get("title"),r.get("date",""))
    if k in seen: continue
    seen.add(k); merged.append(r)

out=os.path.join(DATA,"all_jds.jsonl")
open(out,"w").write("\n".join(json.dumps(r,ensure_ascii=False) for r in merged))
print(f"合并 {len(rows)} 条 -> 去重后 {len(merged)} 份 -> {out}")
for c,n in Counter(r["company"] for r in merged).most_common():
    print(f"  {c:<12}{n}")
