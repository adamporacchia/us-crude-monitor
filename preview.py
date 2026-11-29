"""Pre-render the opening view so document previews can show charts without JavaScript."""
from datetime import date
from html import escape
from math import ceil, floor

def chart(rows, field, monthly=False):
    keys = ("jodi","eia") if monthly else (field,field+"_low",field+"_high")
    numbers = [r[k] for r in rows for k in keys if r[k] is not None]
    lo, hi = floor(min(numbers)), ceil(max(numbers))
    if hi == lo:
        hi += 1
    left, right, top, bottom = 35, 500, 12, 153
    dates = [date.fromisoformat(r["month"]+"-01" if monthly else r["week"]) for r in rows]
    def x(i):
        return left+(dates[i]-dates[0]).days/(dates[-1]-dates[0]).days*(right-left)
    def y(value):
        return bottom-(value-lo)/(hi-lo)*(bottom-top)
    def points(key):
        return [f"{x(i):.2f},{y(r[key]):.2f}" for i,r in enumerate(rows) if r[key] is not None]
    chunks = [f'<svg viewBox="0 0 520 180" role="img" aria-label="{field} chart">']
    step=max(1,ceil((hi-lo)/4))
    for tick in range(lo,hi+1,step):
        yy=y(tick)
        chunks.append(f'<line x1="{left}" x2="{right}" y1="{yy}" y2="{yy}" stroke="#e4ebe2"/><text x="29" y="{yy+4}" text-anchor="end" class="axis">{tick}</text>')
    if not monthly:
        band=points(field+"_high")+points(field+"_low")[::-1]
        chunks.append('<polygon fill="#cce4d6" points="'+" ".join(band)+'"/>')
    for k,style in [(keys[1] if monthly else field+"_mean",'stroke="#657c6c" stroke-dasharray="4 4"'),(field,'stroke="#08745e" stroke-width="2.6"')]:
        # Separate lines when a monthly observation is unavailable or a month is skipped.
        parts=[]; prior=None
        for i,r in enumerate(rows):
            if r[k] is None:
                prior=None;continue
            gap=monthly and prior is not None and (dates[i]-dates[prior]).days>40
            parts.append(("M" if prior is None or gap else "L")+f"{x(i):.2f},{y(r[k]):.2f}")
            prior=i
        chunks.append(f'<path fill="none" {style} d="'+" ".join(parts)+'"/>')
    for j in range(5):
        i=round(j*(len(rows)-1)/4);anchor="start" if j==0 else "end" if j==4 else "middle"
        chunks.append(f'<text x="{x(i):.1f}" y="175" class="axis" text-anchor="{anchor}">{dates[i]:%b %y}</text>')
    return "".join(chunks)+"</svg>"

def opening_view(html,weeks,months,note):
    current,previous,last=weeks[-1],weeks[-2],months[-1]
    def put(tag,id_name,content):
        nonlocal html
        marker=f'id="{id_name}"></{tag}>'
        html=html.replace(marker,f'id="{id_name}">{content}</{tag}>',1)
    put("div","asof","Week ending "+date.fromisoformat(current["week"]).strftime("%d %b %Y"))
    put("b","headline",escape(note["title"]))
    diff=current["cover"]-current["cover_mean"];position="below" if diff<0 else "above"
    put("span","takeaway",f'Inventories covered {current["cover"]:.2f} days of refinery runs, {abs(diff):.2f} days {position} their five-year seasonal mean.')
    tiles=[("Commercial stocks",f'{current["stocks"]:.1f}',"million barrels",f'{current["stocks"]-previous["stocks"]:+.2f} mb vs last week'),
           ("Refinery runs",f'{current["runs4"]:.3f}',"million barrels/day",f'{current["runs4"]-previous["runs4"]:+.3f} mb/d · 4-week average'),
           ("Days of cover",f'{current["cover"]:.2f}',"days",f'{current["cover"]-previous["cover"]:+.2f} day vs last week')]
    put("div","cards","".join(f'<article class="card"><div class="name">{name}</div><div class="value">{value} <small>{unit}</small></div><div class="sub">{change}</div></article>' for name,value,unit,change in tiles))
    for k in ("stocks","cover"):put("div",k,chart(weeks[-52:],k))
    legend='<span><i></i>Observed</span><span><i class="avg"></i>5-year mean</span><span><i class="band"></i>5-year range</span>'
    html=html.replace('<div class="legend weekly"></div>','<div class="legend weekly">'+legend+'</div>')
    put("div","jm","JODI · "+date.fromisoformat(last["month"]+"-01").strftime("%b %Y"))
    put("div","jv",f'{last["jodi"]:.3f} <small>million barrels/day</small>')
    put("p","jtext",escape(note["monthly"]))
    put("div","monthchart",chart(months[-12:],"jodi",True))
    return html
