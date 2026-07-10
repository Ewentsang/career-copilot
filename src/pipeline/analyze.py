import json, os
from collections import defaultdict, Counter

ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA=os.path.join(ROOT,"data")
rows=[json.loads(l) for l in open(os.path.join(DATA,"skills_cache.jsonl")) if l.strip()]
N=len(rows)
CN={"字节跳动","腾讯","智谱","阿里","MiniMax","阿里云","通义千问","阿里国际","阿里控股","DeepSeek"}
def is_cn(r): return r["company"] in CN
cn=[r for r in rows if is_cn(r)]; ov=[r for r in rows if not is_cn(r)]

def freq(subset):
    c=Counter()
    for r in subset:
        for s in set(r["skills"]): c[s]+=1
    return c
allc=freq(rows)

def bar(pct,w=22):
    n=round(pct/100*w); return "█"*n+"·"*(w-n)

print(f"\n{'='*66}\n  AI PM 能力全景 · 中英统一版 (DeepSeek抽取)  样本 {N} 份\n{'='*66}")
print(f"  国内 {len(cn)} 份 | 海外 {len(ov)} 份\n")
print(f"  {'技能':<30}{'总占比':<26} 国内  海外")
print("  "+"-"*60)
cnf,ovf=freq(cn),freq(ov)
for s,c in allc.most_common(30):
    pct=100*c/N; pc=100*cnf[s]/max(len(cn),1); po=100*ovf[s]/max(len(ov),1)
    print(f"  {s:<30}{bar(pct)}{pct:4.0f}% {pc:4.0f}% {po:4.0f}%")

# 中外差异最大
print(f"\n{'='*66}\n  国内 vs 海外 差异最大的能力\n{'='*66}")
diff=[]
for s in allc:
    pc=100*cnf[s]/max(len(cn),1); po=100*ovf[s]/max(len(ov),1)
    diff.append((s,pc,po,pc-po))
print("  更偏国内 ▲:")
for s,pc,po,d in sorted(diff,key=lambda x:-x[3])[:6]:
    print(f"    {s:<30} 国内{pc:3.0f}% vs 海外{po:3.0f}%  ({d:+.0f})")
print("  更偏海外 ▼:")
for s,pc,po,d in sorted(diff,key=lambda x:x[3])[:6]:
    print(f"    {s:<30} 国内{pc:3.0f}% vs 海外{po:3.0f}%  ({d:+.0f})")

# 趋势(按季度)
def q(d):
    if not d or len(d)<7: return None
    return f"{d[:4]}Q{(int(d[5:7])-1)//3+1}"
b=defaultdict(list)
for r in rows:
    qq=q(r["date"])
    if qq: b[qq].append(r)
qs=[x for x in sorted(b) if len(b[x])>=12]
print(f"\n{'='*66}\n  能力趋势 (按季度, 各季JD占比%)\n{'='*66}")
print("  季度样本: "+", ".join(f"{x}={len(b[x])}" for x in qs))
if len(qs)>=2:
    print("\n  "+f"{'技能':<28}"+"".join(f"{x:>9}" for x in qs)+"  变化")
    tr=[]
    for s in allc:
        vals=[100*sum(1 for r in b[x] if s in r["skills"])/len(b[x]) for x in qs]
        tr.append((s,vals,vals[-1]-vals[0]))
    for s,vals,d in sorted(tr,key=lambda x:-x[1][-1])[:16]:
        a="▲" if d>=8 else("▼" if d<=-8 else "–")
        print("  "+f"{s:<28}"+"".join(f"{v:8.0f}%" for v in vals)+f" {a}{d:+.0f}")
    print("\n  升温 ▲:")
    for s,vals,d in sorted(tr,key=lambda x:-x[2])[:5]: print(f"    {s:<28}{vals[0]:.0f}%→{vals[-1]:.0f}% ({d:+.0f})")
    print("  降温 ▼:")
    for s,vals,d in sorted(tr,key=lambda x:x[2])[:5]: print(f"    {s:<28}{vals[0]:.0f}%→{vals[-1]:.0f}% ({d:+.0f})")

# 级别分布
print(f"\n{'='*66}\n  级别分布\n{'='*66}")
sen=Counter(r.get("seniority","") for r in rows)
for k,v in sen.most_common(): print(f"  {k or '未标':<10}{v}")
