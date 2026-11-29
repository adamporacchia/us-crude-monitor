"""A one-page oil market brief generated from the dashboard's observations."""
from datetime import date
from math import floor, ceil
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph

INK, DEEP, TEAL, MUTED, BAND, PALE = map(HexColor, ("#162822","#153D33","#067560","#516960","#C9E2D5","#EEF5EF"))
EIA_STOCK = "https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s=WCESTUS1&f=W"
EIA_RUN = "https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s=WCRRIUS2&f=W"
JODI = "https://www.jodidata.org/oil/database/data-downloads.aspx"

def fmt_date(s):
    return date.fromisoformat(s).strftime("%d %b %Y")

def movement(x, up, down, flat):
    return up if x > 1e-8 else down if x < -1e-8 else flat

def commentary(weeks, months):
    w, p, m = weeks[-1], weeks[-2], months[-1]
    ds = w["stocks"] - p["stocks"]
    dc = w["cover"] - p["cover"]
    stock_gap = w["stocks"] - w["stocks_mean"]
    cover_gap = w["cover"] - w["cover_mean"]
    noun = movement(ds,"build","draw","change")
    headline = "Stocks " + movement(ds,"rose","fell","held steady") + ". Cover " + movement(dc,"rose","fell","held steady") + "."
    location = "below" if w["stocks"] < w["stocks_low"] else "above" if w["stocks"] > w["stocks_high"] else "inside"
    body = (f'Commercial crude closed at {w["stocks"]:.3f} million barrels, a {abs(ds):.2f} million barrel {noun}. '
            f'Stocks were {location} the five-year range of {w["stocks_low"]:.1f}–{w["stocks_high"]:.1f} million barrels '
            f'and {abs(stock_gap):.2f} million {movement(stock_gap,"above","below","from")} its mean.')
    flow = (f'Four-week crude runs averaged {w["runs4"]:.3f} million barrels a day, a {100*(w["runs4"]/p["runs4"]-1):+.1f}% '
            f'weekly change against {100*(w["stocks"]/p["stocks"]-1):+.1f}% for inventories. '
            f'Cover moved from {p["cover"]:.2f} to {w["cover"]:.2f} days, '
            f'{abs(cover_gap):.2f} days {movement(cover_gap,"above","below","from")} its five-year mean of {w["cover_mean"]:.2f}.')
    month_name = date.fromisoformat(m["month"]+"-01").strftime("%B %Y")
    monthly = f'JODI reported U.S. refinery crude intake of {m["jodi"]:.3f} million barrels a day in {month_name}.'
    if m["eia"] is not None:
        gap = (m["jodi"]-m["eia"])*1000
        monthly += (f' EIA weekly estimates averaged {m["eia"]:.3f} over the same calendar month. '
                    f'The two estimates differ by {abs(gap):.0f} thousand barrels a day.')
    required = p["cover"]*(w["runs4"]-p["runs4"])
    watch = (f'Keeping the prior week’s cover at the new run rate would have required stocks to '
             f'{movement(required,"rise","fall","change")} by {abs(required):.2f} million barrels. '
             f'The actual {noun} was {abs(ds):.2f} million. Watch whether the next inventory change keeps pace with throughput.')
    return dict(title=headline,stock=body,flow=flow,monthly=monthly,watch=watch)

def write_pdf(path, weeks, months, note):
    c=Canvas(str(path),pagesize=A4,invariant=1,pageCompression=1)
    width,height=A4
    c.setTitle("U.S. crude monitor | "+fmt_date(weeks[-1]["week"]));c.setAuthor("Adam Poracchia")
    def label(x,y,s,sz=10,bold=False,col=INK):
        c.setFillColor(col);c.setFont("Helvetica-Bold" if bold else "Helvetica",sz);c.drawString(x,y,s)
    def para(y, text, sz=10.8, leading=15):
        p=Paragraph(text,ParagraphStyle("body",fontName="Helvetica",fontSize=sz,leading=leading,textColor=INK))
        _,h=p.wrap(width-84,700);p.drawOn(c,42,y-h);return y-h
    label(42,795,"U.S. CRUDE MONITOR",11,True,TEAL);label(384,795,"WEEK ENDING  "+fmt_date(weeks[-1]["week"]).upper(),9,True,MUTED)
    c.setStrokeColor(BAND);c.line(42,781,width-42,781)
    label(42,737,note["title"],30,True);label(42,712,"U.S. commercial crude inventories and refinery throughput",11,False,MUTED)
    c.setFillColor(PALE);c.roundRect(42,625,width-84,65,12,fill=1,stroke=0)
    w=weeks[-1]
    for x,t,v in [(56,"COMMERCIAL STOCKS",f'{w["stocks"]:.1f} mb'),(229,"FOUR-WEEK RUNS",f'{w["runs4"]:.3f} mb/d'),(407,"DAYS OF COVER",f'{w["cover"]:.2f} days')]:
        label(x,665,t,8,True,MUTED);label(x,639,v,19,True)
    label(42,597,"The weekly balance",15,True)
    bottom=para(584,note["stock"]+" "+note["flow"])
    y=bottom-24;label(42,y,"Days of refinery cover",15,True)
    label(42,y-16,"Last 13 weeks   /   days",9,False,MUTED)
    top=y-30;base=top-130;left=65;right=width-53
    rows=weeks[-13:]
    lo=floor(min(min(r["cover"],r["cover_low"]) for r in rows))-.15
    hi=ceil(max(max(r["cover"],r["cover_high"]) for r in rows))+.15
    def xy(i,v):
        return left+i*(right-left)/(len(rows)-1), base+(v-lo)*(top-base)/(hi-lo)
    for tick in range(ceil(lo),floor(hi)+1):
        if tick%2: continue
        _,yy=xy(0,tick);c.setStrokeColor(PALE);c.line(left,yy,right,yy);label(42,yy-3,str(tick),8,False,MUTED)
    def series(field):return [xy(i,r[field]) for i,r in enumerate(rows)]
    def draw(points,color,fill=False):
        p=c.beginPath();p.moveTo(*points[0])
        for point in points[1:]:p.lineTo(*point)
        if fill:p.close()
        c.setFillColor(color);c.setStrokeColor(color);c.drawPath(p,fill=int(fill),stroke=int(not fill))
    draw(series("cover_high")+series("cover_low")[::-1],BAND,True)
    c.setDash(3,3);c.setLineWidth(1);draw(series("cover_mean"),MUTED)
    c.setDash();c.setLineWidth(2);draw(series("cover"),TEAL)
    for i in (0,4,8,12):
        x,_=xy(i,lo);label(x-12,base-13,date.fromisoformat(rows[i]["week"]).strftime("%d %b"),8,False,MUTED)
    label(42,base-31,"Solid   Observed        /        Dashed   Five-year mean        /        Shaded   Five-year range",8,False,MUTED)
    y=base-57
    for heading,body in [("Monthly cross-check",note["monthly"]),("What to watch",note["watch"])]:
        label(42,y,heading,13,True);y=para(y-8,body,10,13.5)-22
    if y<65: raise ValueError("Brief overflow. Review the note layout before publishing.")
    c.setStrokeColor(BAND);c.line(42,74,width-42,74)
    label(42,59,"Stocks exclude the Strategic Petroleum Reserve. Cover uses a four-week trailing average of crude inputs.",8,False,MUTED)
    label(42,46,"Seasonal range   Same ISO week in each of the prior five years. All calculations use unrounded inputs.",8,False,MUTED)
    label(42,27,"Adam Poracchia",9,True)
    for x,t,url in [(354,"EIA stocks",EIA_STOCK),(417,"EIA runs",EIA_RUN),(470,"JODI-Oil",JODI)]:
        label(x,27,t,8,True,TEAL);c.linkURL(url,(x,24,x+44,37),relative=0)
    c.showPage();c.save()
