(function dashboard(){
  "use strict";
  const get=id=>document.getElementById(id);
  const data=JSON.parse(get("data").textContent);
  const {weeks,months}=data;
  const n=(v,d=1)=>v.toFixed(d);
  function dateLabel(s,options){
    const date=new Date((s.length===7?s+"-01":s)+"T12:00:00Z");
    return date.toLocaleDateString("en-GB",{timeZone:"UTC",...options});
  }
  const fullDate=s=>dateLabel(s,{day:"numeric",month:"short",year:"numeric"});
  const monthDate=s=>dateLabel(s,{month:"short",year:"numeric"});
  function element(tag,attrs,text){
    const node=document.createElementNS("http://www.w3.org/2000/svg",tag);
    for(const [key,value] of Object.entries(attrs))node.setAttribute(key,value);
    if(text!==undefined)node.textContent=text;
    return node;
  }
  function plot(id,rows,field,monthly=false){
    const host=get(id);host.replaceChildren();
    const width=Math.max(230,host.clientWidth),height=monthly?158:180;
    const left=32,right=width-13,top=12,bottom=height-24;
    const series=monthly?["jodi","eia"]:[field,field+"_low",field+"_high"];
    const values=rows.flatMap(r=>series.map(f=>r[f])).filter(Number.isFinite);
    const min=Math.min(...values),max=Math.max(...values);
    const rough=(max-min)/3.6||1,power=10**Math.floor(Math.log10(rough));
    const step=([1,2,2.5,5,10].find(k=>k*power>=rough)||10)*power;
    const lo=Math.floor((min-.015*(max-min))/step)*step,hi=Math.ceil((max+.015*(max-min))/step)*step;
    const periods=rows.map(r=>monthly?r.month:r.week);
    const dates=periods.map(s=>Date.parse(s.length===7?s+"-01":s));
    const x=i=>left+(dates[i]-dates[0])/(dates.at(-1)-dates[0]||1)*(right-left);
    const y=v=>bottom-(v-lo)/(hi-lo||1)*(bottom-top);
    const svg=element("svg",{viewBox:`0 0 ${width} ${height}`,tabindex:0,role:"img","aria-label":(monthly?"Monthly U.S. refinery intake":field==="stocks"?"Commercial stocks":"Days of refinery cover")+". Use left and right arrows to inspect values."});host.append(svg);
    for(let t=lo;t<=hi+step/100;t+=step){
      svg.append(element("line",{x1:left,x2:right,y1:y(t),y2:y(t),stroke:"#e4ebe2"}));
      svg.append(element("text",{x:left-5,y:y(t)+3,"text-anchor":"end",class:"axis"},String(+t.toFixed(2))));
    }
    const ticks=width<370?3:5;
    for(let j=0;j<ticks;j++){
      const i=Math.round(j*(rows.length-1)/(ticks-1));
      const opts=monthly||rows.length>=52?{month:"short",year:"2-digit"}:{day:"numeric",month:"short"};
      svg.append(element("text",{x:x(i),y:height-3,"text-anchor":j===0?"start":j===ticks-1?"end":"middle",class:"axis"},dateLabel(periods[i],opts)));
    }
    const pts=k=>rows.map((r,i)=>x(i)+","+y(r[k]));
    if(!monthly)svg.append(element("polygon",{points:pts(field+"_high").concat(pts(field+"_low").reverse()).join(" "),fill:"#cce4d6"}));
    function line(k,dashed){
      let commands=[],last=null;
      rows.forEach((r,i)=>{
        if(!Number.isFinite(r[k])){last=null;return;}
        const gap=monthly&&last!==null&&dates[i]-dates[last]>40*86400000;
        commands.push((last===null||gap?"M":"L")+x(i)+" "+y(r[k]));last=i;
      });
      svg.append(element("path",{d:commands.join(" "),fill:"none",stroke:dashed?"#657c6c":"#08745e","stroke-width":dashed?1.5:2.6,"stroke-dasharray":dashed?"4 4":"none","stroke-linejoin":"round","stroke-linecap":"round"}));
    }
    line(monthly?"eia":field+"_mean",true);line(field,false);
    const end=rows.length-1;
    svg.append(element("circle",{cx:x(end),cy:y(rows[end][field]),r:3.4,fill:"#08745e",stroke:"white","stroke-width":1.2}));
    const cursor=element("line",{y1:top,y2:bottom,stroke:"#748b7b","stroke-dasharray":"2 3",visibility:"hidden"});svg.append(cursor);
    const tip=document.createElement("div");tip.className="tip";tip.hidden=true;tip.setAttribute("role","status");host.append(tip);
    let index=end;
    function show(i){
      index=Math.max(0,Math.min(end,i));const r=rows[index],digits=field==="stocks"?1:2;
      const content=monthly?`JODI ${n(r.jodi,3)} mb/d<br>EIA ${r.eia===null?"unavailable":n(r.eia,3)+" mb/d"}`:
        `Observed ${n(r[field],digits)} ${field==="stocks"?"mb":"days"}<br>Mean ${n(r[field+"_mean"],digits)}<br>Range ${n(r[field+"_low"],digits)}–${n(r[field+"_high"],digits)}`;
      tip.innerHTML=`<strong>${monthly?monthDate(r.month):fullDate(r.week)}</strong>${content}`;
      tip.hidden=false;tip.style.left=Math.max(0,Math.min(width-tip.offsetWidth,x(index)+(x(index)>width*.55?-tip.offsetWidth-8:8)))+"px";
      cursor.setAttribute("x1",x(index));cursor.setAttribute("x2",x(index));cursor.setAttribute("visibility","visible");
    }
    function hide(){tip.hidden=true;cursor.setAttribute("visibility","hidden");}
    function hover(event){
      const box=svg.getBoundingClientRect(), px=(event.clientX-box.left)*width/box.width;
      let best=0;for(let i=1;i<rows.length;i++)if(Math.abs(x(i)-px)<Math.abs(x(best)-px))best=i;
      show(best);
    }
    svg.addEventListener("pointermove",hover);svg.addEventListener("pointerdown",hover);
    svg.addEventListener("pointerleave",hide);svg.addEventListener("focus",()=>show(index));svg.addEventListener("blur",hide);
    svg.addEventListener("keydown",event=>{
      if(["ArrowLeft","ArrowRight","Home","End"].includes(event.key)){event.preventDefault();show(event.key==="Home"?0:event.key==="End"?end:index+(event.key==="ArrowLeft"?-1:1));}
      if(event.key==="Escape")hide();
    });
  }
  let windowSize=52;
  function weekly(){
    const rows=weeks.slice(-windowSize);
    plot("stocks",rows,"stocks");plot("cover",rows,"cover");
    for(const b of get("windows").children)b.setAttribute("aria-pressed",String(+b.value===windowSize));
  }
  for(const [count,label] of [[13,"13W"],[26,"26W"],[52,"52W"],[weeks.length,"All"]]){
    const btn=document.createElement("button");btn.textContent=label;btn.value=count;
    btn.setAttribute("aria-label",count+" weeks");btn.onclick=()=>{windowSize=count;weekly();};get("windows").append(btn);
  }
  function draw(){weekly();plot("monthchart",months.slice(-12),"jodi",true);}
  draw();let frame;window.addEventListener("resize",()=>{cancelAnimationFrame(frame);frame=requestAnimationFrame(draw);});
  get("hist").innerHTML=weeks.slice().reverse().map(r=>`<tr><td>${r.week}</td><td>${n(r.stocks,3)}</td><td>${n(r.stocks_low)}–${n(r.stocks_high)}</td><td>${n(r.runs4,3)}</td><td>${n(r.cover,2)}</td><td>${n(r.cover_low,2)}–${n(r.cover_high,2)}</td></tr>`).join("");
  function save(content,name){
    const url=URL.createObjectURL(new Blob([content],{type:"text/csv;charset=utf-8"}));
    const a=document.createElement("a");a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1500);
  }
  get("wc").onclick=()=>save(data.weeklyCsv,"weekly_metrics.csv");get("mc").onclick=()=>save(data.monthlyCsv,"monthly_intake.csv");
})();
