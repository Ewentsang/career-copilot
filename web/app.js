const FONT="ZCOOL KuaiLe, sans-serif";
const C={gold:"#FBD000",red:"#E52521",blue:"#3B6BDB",green:"#43B047",ink:"#1a1a1a",brick:"#C84C0C"};
const axis={axisLine:{lineStyle:{color:C.ink,width:2}},axisLabel:{color:C.ink,fontFamily:FONT,fontSize:13},splitLine:{lineStyle:{color:"#ddd"}}};
const $=s=>document.querySelector(s);

/* 数字滚动 */
document.querySelectorAll('.num[data-count]').forEach(el=>{
  const t=+el.dataset.count; let n=0; const step=Math.max(1,Math.round(t/40));
  const iv=setInterval(()=>{n+=step; if(n>=t){n=t;clearInterval(iv)} el.textContent=n},25);
});

const RADAR=["Prompt Engineering","AI Agents/智能体","Model Evaluation/评测","LLM/大模型","Data Analysis/数据分析","User Research/用户研究","Product Strategy/产品战略","Roadmap/产品规划","Coding/编程能力","Metrics & KPI/指标"];
const short=s=>{const p=s.split("/");if(p.length>1&&/[一-鿿]/.test(p[p.length-1]))p.pop();return p.join("/");};

/* ---------- 能力全景 + 中外 ---------- */
fetch("/data/panorama.json").then(r=>r.json()).then(d=>{
  const top=d.skills.slice(0,18).reverse();
  echarts.init($("#chart-panorama")).setOption({
    grid:{left:150,right:50,top:20,bottom:30},
    tooltip:{},
    xAxis:{type:"value",max:100,...axis,axisLabel:{...axis.axisLabel,formatter:"{value}%"}},
    yAxis:{type:"category",data:top.map(x=>short(x.skill)),...axis},
    series:[{type:"bar",data:top.map(x=>x.pct),itemStyle:{color:C.gold,borderColor:C.ink,borderWidth:2},
      label:{show:true,position:"right",formatter:"{c}%",fontFamily:FONT,color:C.ink}}]
  });

  // 中外差异
  const diff=d.skills.map(x=>({s:x.skill,cn:x.cn,ov:x.ov,dd:x.cn-x.ov}));
  const cnTop=[...diff].sort((a,b)=>b.dd-a.dd).slice(0,5);
  const ovTop=[...diff].sort((a,b)=>a.dd-b.dd).slice(0,5);
  $("#vs-cn").innerHTML=cnTop.map(x=>`<li>${short(x.s)} <b>国内${x.cn}%</b> · 海外${x.ov}%</li>`).join("");
  $("#vs-ov").innerHTML=ovTop.map(x=>`<li>${short(x.s)} 国内${x.cn}% · <b>海外${x.ov}%</b></li>`).join("");

  const vs=d.skills.slice(0,14).reverse();
  echarts.init($("#chart-vs")).setOption({
    grid:{left:150,right:40,top:40,bottom:30},
    legend:{data:["国内","海外"],textStyle:{fontFamily:FONT,fontSize:14},top:6},
    tooltip:{},
    xAxis:{type:"value",max:100,...axis,axisLabel:{...axis.axisLabel,formatter:"{value}%"}},
    yAxis:{type:"category",data:vs.map(x=>short(x.skill)),...axis},
    series:[
      {name:"国内",type:"bar",data:vs.map(x=>x.cn),itemStyle:{color:C.red,borderColor:C.ink,borderWidth:2}},
      {name:"海外",type:"bar",data:vs.map(x=>x.ov),itemStyle:{color:C.blue,borderColor:C.ink,borderWidth:2}}
    ]
  });
});

/* ---------- 趋势 ---------- */
fetch("/data/trend.json").then(r=>r.json()).then(d=>{
  $("#risers").innerHTML=d.risers.map(x=>`<li><span>${short(x.skill)}</span><span class="d">+${x.delta}</span></li>`).join("");
  $("#fallers").innerHTML=d.fallers.map(x=>`<li><span>${short(x.skill)}</span><span class="d">${x.delta}</span></li>`).join("");
  const top=[...d.skills].sort((a,b)=>b.values[b.values.length-1]-a.values[a.values.length-1]).slice(0,6);
  const palette=[C.red,C.blue,C.green,C.gold,C.brick,"#9b59b6"];
  echarts.init($("#chart-trend")).setOption({
    grid:{left:50,right:30,top:50,bottom:36},
    legend:{textStyle:{fontFamily:FONT,fontSize:12},top:6,type:"scroll"},
    tooltip:{trigger:"axis"},
    xAxis:{type:"category",data:d.quarters,...axis},
    yAxis:{type:"value",max:100,...axis,axisLabel:{...axis.axisLabel,formatter:"{value}%"}},
    series:top.map((x,i)=>({name:short(x.skill),type:"line",data:x.values,smooth:false,
      lineStyle:{width:3,color:palette[i]},itemStyle:{color:palette[i]},symbolSize:8}))
  });
});

/* ---------- 岗位榜 ---------- */
let JOBS=[];
fetch("/data/jobs.json").then(r=>r.json()).then(d=>{
  JOBS=d;
  const uniq=(k,fmt=x=>x)=>[...new Set(d.map(fmt).flat())].filter(Boolean).sort();
  fill("#f-company",["全部公司",...uniq("company",x=>x.company)]);
  fill("#f-years",["全部年限","1年","2年","3年"]);
  const cities=[...new Set(d.map(x=>(x.location||"").split(/[\/、,，]/)).flat().map(s=>s.trim()).filter(Boolean))].sort();
  fill("#f-city",["全部城市",...cities]);
  ["#f-company","#f-years","#f-city"].forEach(s=>$(s).onchange=renderJobs);
  renderJobs();
});
function fill(sel,arr){$(sel).innerHTML=arr.map(x=>`<option>${x}</option>`).join("")}
function renderJobs(){
  const co=$("#f-company").value, yr=$("#f-years").value, ci=$("#f-city").value;
  let list=JOBS.filter(j=>
    (co.startsWith("全部")||j.company===co) &&
    (yr.startsWith("全部")||String(j.years)+"年"===yr) &&
    (ci.startsWith("全部")||(j.location||"").includes(ci)));
  $("#job-count").textContent=`共 ${list.length} 关`;
  $("#job-list").innerHTML=list.map(j=>`
    <div class="job-card">
      <span class="co">${j.company}</span>
      <div class="t">${j.title}</div>
      <div class="meta">${j.years?j.years+"年":"经验不限"} · ${j.location||"—"}</div>
      <div class="sk">${(j.skills||[]).slice(0,6).map(s=>`<span>${short(s)}</span>`).join("")}</div>
    </div>`).join("") || `<p style="font-size:18px">这个筛选下暂时没有关卡 🕳️</p>`;
}

/* ---------- 匹配 ---------- */
function renderMatch(m){
  $("#persona").textContent="🍄 "+m.name+" — "+m.desc;
  // 雷达
  echarts.init($("#chart-radar")).setOption({
    radar:{indicator:RADAR.map(s=>({name:short(s),max:3})),
      axisName:{color:C.ink,fontFamily:FONT,fontSize:12},splitLine:{lineStyle:{color:"#ccc"}},splitArea:{show:false}},
    series:[{type:"radar",data:[{value:RADAR.map(s=>m.levels[s]||0),
      areaStyle:{color:"rgba(229,37,33,.35)"},lineStyle:{color:C.red,width:3},itemStyle:{color:C.red}}]}]
  });
  $("#match-top").innerHTML=m.top_matches.map(t=>`
    <div class="mrow">
      <span class="sc">${t.score}%</span> <span class="mt">[${t.company}] ${t.title}</span>
      <div class="meta" style="font-size:13px;color:#666">${t.years?t.years+"年":""} ${t.location||""}</div>
      ${t.miss&&t.miss.length?`<div class="mm">缺：${t.miss.map(short).join("、")}</div>`:""}
    </div>`).join("");
  $("#gap-list").innerHTML=`<div class="gap-list">`+m.gaps.map(g=>
    `<div class="goomba">👾 ${short(g.skill)}<span class="g-pct">${g.pct}% 岗要求</span></div>`).join("")+`</div>`;
}
fetch("/data/demo_match.json").then(r=>r.json()).then(renderMatch);

$("#run-match").onclick=async()=>{
  const resume=$("#resume").value.trim();
  if(resume.length<20){alert("多贴点背景吧（至少 20 字）");return}
  const btn=$("#run-match"); btn.disabled=true; const old=btn.textContent; btn.textContent="🪙 分析中…";
  try{
    const r=await fetch("/api/match",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({resume})});
    const d=await r.json();
    if(d.error){$("#match-top").innerHTML=`<div class="err">${d.error}</div>`}
    else renderMatch({name:"你",desc:"基于你粘贴的简历实时分析",levels:d.levels,top_matches:d.top_matches,gaps:d.gaps});
    $("#match-result").scrollIntoView({behavior:"smooth"});
  }catch(e){$("#match-top").innerHTML=`<div class="err">分析失败，请重试</div>`}
  btn.disabled=false; btn.textContent=old;
};

window.addEventListener("resize",()=>document.querySelectorAll(".chart").forEach(c=>{
  const i=echarts.getInstanceByDom(c); if(i)i.resize();
}));
