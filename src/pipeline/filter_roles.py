import json, re, os
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA=os.path.join(ROOT,"data")
raw={ (r["company"],r["title"],r.get("date","")):r for r in (json.loads(l) for l in open(os.path.join(DATA,"all_jds.jsonl")) if l.strip()) }
cache={ r["_key"]:r for r in (json.loads(l) for l in open(os.path.join(DATA,"skills_cache.jsonl")) if l.strip()) }

cn_num={'一':1,'两':2,'二':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'十':10}
def min_years(*texts):
    for t in texts:
        t=str(t or "")
        if not t: continue
        # 阿拉伯数字
        m=re.search(r'(\d+)\s*[-~到至]\s*(\d+)\s*年', t)
        if m: return int(m.group(1))
        m=re.search(r'(\d+)\s*年以上', t)
        if m: return int(m.group(1))
        m=re.search(r'(\d+)\s*年', t)
        if m: return int(m.group(1))
        # 中文数字
        m=re.search(r'([一二两三四五六七八十]+)\s*年', t)
        if m:
            ch=m.group(1)
            return cn_num.get(ch[0], None)
    return None

def is_campus(title):
    return bool(re.search(r'实习|校招|校园|intern|graduate|new grad|campus', title, re.I))

hits=[]
for key,r in raw.items():
    title=r["title"]
    if is_campus(title): continue
    c=cache.get(r["company"]+"|"+r["title"]+"|"+r.get("date",""),{})
    my=min_years(r.get("years",""), c.get("years",""), r.get("body","")[:400])
    sen=c.get("seniority","")
    # 1-3年:显式年限在1..3;或无年限但级别junior/mid且标题不含资深/高级/senior/staff/lead/总监
    senior_kw=re.search(r'资深|高级|专家|总监|staff|principal|lead|director|senior|head', title, re.I)
    if my is not None:
        ok = 1 <= my <= 3
    else:
        ok = sen in ("junior","mid") and not senior_kw
    if ok:
        hits.append((r["company"], title, my, r.get("years","") or c.get("years",""), sen, r.get("location","")))

# 只看国内(社招语境),排序
cnset={"字节跳动","腾讯","智谱","阿里","MiniMax","阿里云","通义千问","阿里国际","阿里控股","DeepSeek"}
cn=[h for h in hits if h[0] in cnset]
ov=[h for h in hits if h[0] not in cnset]
print(f"符合 1-3年 的岗位: 国内 {len(cn)} 个, 海外 {len(ov)} 个\n")
print("="*80)
print("  国内(社招 1-3年)")
print("="*80)
for comp,title,my,yr,sen,loc in sorted(cn, key=lambda x:(x[0], x[2] or 9)):
    yshow = (f"{my}年" if my is not None else f"[{sen}]")
    print(f"  [{comp:<5}] {title[:42]:<42} {yshow:<6} {loc[:12]}")

# 导出 + 汇总
import csv
from collections import Counter
os.makedirs(os.path.join(DATA,"outputs"),exist_ok=True)
with open(os.path.join(DATA,"outputs","junior_1to3.csv"),"w",newline="") as f:
    w=csv.writer(f); w.writerow(["公司","职位","最低年限","年限原文","级别","地点"])
    for h in sorted(cn+ov, key=lambda x:(x[0], x[2] or 9)): w.writerow(h)

print("\n"+"="*60)
print("  各公司符合 1-3年 数量")
print("="*60)
for c,n in Counter(h[0] for h in cn).most_common():
    print(f"  {c:<10}{n}")

print("\n"+"="*70)
print("  ★ AI方向 的 1-3年岗位(最对口)")
print("="*70)
import re
ai=[h for h in cn if re.search(r'AI|大模型|模型|Agent|AIGC|LLM|智能|生成|多模态|Prompt', h[1], re.I)]
for comp,title,my,yr,sen,loc in sorted(ai,key=lambda x:(x[2] or 9, x[0])):
    yshow=(f"{my}年" if my is not None else f"[{sen}]")
    print(f"  {yshow:<5} [{comp:<5}] {title[:44]:<44} {loc[:10]}")
print(f"\n  → AI方向 1-3年 共 {len(ai)} 个；完整清单已存 data/outputs/junior_1to3.csv")
