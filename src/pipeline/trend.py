import json, os
from collections import defaultdict, Counter
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA=os.path.join(ROOT,"data")
rows=[json.loads(l) for l in open(os.path.join(DATA,"skills_cache.jsonl")) if l.strip()]

CUT="2025-07"   # 最近12个月首发
recent=[r for r in rows if r.get("date","") >= CUT]
old=[r for r in rows if r.get("date","") and r["date"]<CUT]
print(f"总 {len(rows)} | 最近12月首发 {len(recent)} | 剔除的老岗 {len(old)}")

def freq(sub):
    c=Counter()
    for r in sub:
        for s in set(r["skills"]): c[s]+=1
    return {s:100*n/max(len(sub),1) for s,n in c.items()}

# 横截面稳不稳:全量 vs 仅最近
fa=freq(rows); fr=freq(recent)
print(f"\n{'='*58}\n  横截面对比:全量 vs 仅最近12月 (验证是否稳定)\n{'='*58}")
print(f"  {'技能':<28}{'全量':>6}{'最近':>7}{'差':>6}")
for s,_ in Counter({k:v for k,v in fa.items()}).most_common()[:12]:
    print(f"  {s:<28}{fa.get(s,0):5.0f}%{fr.get(s,0):6.0f}%{fr.get(s,0)-fa.get(s,0):+5.0f}")

# 趋势:仅最近,按季度
def q(d): return f"{d[:4]}Q{(int(d[5:7])-1)//3+1}" if d and len(d)>=7 else None
b=defaultdict(list)
for r in recent:
    qq=q(r["date"])
    if qq: b[qq].append(r)
qs=[x for x in sorted(b) if len(b[x])>=10]
print(f"\n{'='*58}\n  趋势(仅最近12月首发, 按季度)\n{'='*58}")
print("  季度样本: "+", ".join(f"{x}={len(b[x])}" for x in qs))
allsk=set(s for r in recent for s in r["skills"])
tr=[]
for s in allsk:
    vals=[100*sum(1 for r in b[x] if s in r["skills"])/len(b[x]) for x in qs]
    tr.append((s,vals,vals[-1]-vals[0]))
if len(qs)>=2:
    print("\n  "+f"{'技能':<28}"+"".join(f"{x:>9}" for x in qs)+"  变化")
    for s,vals,d in sorted(tr,key=lambda x:-x[1][-1])[:16]:
        a="▲" if d>=8 else("▼" if d<=-8 else "–")
        print("  "+f"{s:<28}"+"".join(f"{v:8.0f}%" for v in vals)+f" {a}{d:+.0f}")
    print("\n  升温 ▲:")
    for s,vals,d in sorted(tr,key=lambda x:-x[2])[:5]: print(f"    {s:<26}{vals[0]:.0f}%→{vals[-1]:.0f}% ({d:+.0f})")
    print("  降温 ▼:")
    for s,vals,d in sorted(tr,key=lambda x:x[2])[:5]: print(f"    {s:<26}{vals[0]:.0f}%→{vals[-1]:.0f}% ({d:+.0f})")
