"""Weekly seasonal benchmarks and a day-weighted monthly cross-check."""
import calendar
from datetime import date, timedelta
from math import isfinite
from statistics import mean

WEEK = timedelta(days=7)

def reference_friday(year, week):
    final_week = date(year, 12, 28).isocalendar()[1]
    return date.fromisocalendar(year, min(week, final_week), 5)

def weekly_metrics(inputs):
    by_date = {}
    for record in inputs:
        day = date.fromisoformat(record["week"])
        stock, run = float(record["stocks_kb"])/1000, float(record["runs_kbd"])/1000
        if day.weekday() != 4 or day in by_date or not all(isfinite(x) and x > 0 for x in (stock, run)):
            raise ValueError(f"Invalid weekly observation: {day}")
        by_date[day] = dict(week=day.isoformat(), stocks=stock, runs=run)
    dates = sorted(by_date)
    if any(b-a != WEEK for a,b in zip(dates, dates[1:])):
        raise ValueError("Missing EIA week. Check the source before publishing.")
    for i in range(3, len(dates)):
        row = by_date[dates[i]]
        row["runs4"] = mean(by_date[d]["runs"] for d in dates[i-3:i+1])
        row["cover"] = row["stocks"]/row["runs4"]

    results = []
    for day in dates:
        year, week, _ = day.isocalendar()
        peers = [reference_friday(y, week) for y in range(year-5, year)]
        if not all("cover" in by_date.get(p,{}) for p in peers):
            continue
        row = by_date[day].copy()
        for field in ("stocks","cover"):
            values = [by_date[d][field] for d in peers]
            row[field+"_low"], row[field+"_mean"], row[field+"_high"] = min(values), mean(values), max(values)
        row["peers"] = "|".join(p.isoformat() for p in peers)
        results.append(row)
    if len(results) < 52:
        raise ValueError("Fewer than 52 weeks have the full five-year reference.")
    return results

def monthly_metrics(weekly, monthly):
    # Each weekly flow represents seven days ending Friday. Split weeks at month-end.
    daily = {}
    for row in weekly:
        end = date.fromisoformat(row["week"])
        for offset in range(7):
            daily[end-timedelta(days=offset)] = float(row["runs_kbd"])/1000
    out = []
    for row in monthly:
        start = date.fromisoformat(row["month"]+"-01")
        days = [start + timedelta(days=i) for i in range(calendar.monthrange(start.year,start.month)[1])]
        rate = mean(daily[d] for d in days) if all(d in daily for d in days) else None
        out.append(dict(month=row["month"], jodi=float(row["intake_kbd"])/1000, eia=rate, assessment=row["assessment"]))
    return out
