"""Build the offline dashboard, market brief and CSVs. Use --refresh for new data."""
import argparse
import base64
import csv
import io
import json
import tempfile
from pathlib import Path

from analysis import monthly_metrics, weekly_metrics
from market_note import commentary, write_pdf
from preview import opening_view
from sources import collect

ROOT = Path(__file__).resolve().parent
WEEK_COLUMNS = {
    "week":"week_ending", "stocks":"stocks_million_bbl", "runs":"runs_million_bbl_per_day",
    "runs4":"runs_4w_million_bbl_per_day","cover":"cover_days",
    "stocks_low":"stocks_5y_min_million_bbl","stocks_mean":"stocks_5y_mean_million_bbl",
    "stocks_high":"stocks_5y_max_million_bbl","cover_low":"cover_5y_min_days",
    "cover_mean":"cover_5y_mean_days","cover_high":"cover_5y_max_days","peers":"five_reference_fridays"
}
MONTH_COLUMNS = {"month":"month","jodi":"jodi_million_bbl_per_day","eia":"eia_calendar_weighted_million_bbl_per_day","assessment":"jodi_assessment_code"}

def csv_text(rows, columns=None):
    columns = columns or {k:k for k in rows[0]}
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(columns.values())
    for row in rows:
        writer.writerow(round(row[k],8) if isinstance(row[k],float) else row[k] for k in columns)
    return stream.getvalue()

def read_inputs(name):
    with (ROOT/"data"/name).open(encoding="utf-8",newline="") as f:
        return list(csv.DictReader(f))

def build(refresh=False, source_dir=None):
    update = refresh or source_dir is not None
    if update:
        eia, jodi, meta = collect(source_dir)
        for name, key, last in [("eia_weekly.csv","week",eia[-1]["week"]),("jodi_monthly.csv","month",jodi[-1]["month"])]:
            if (ROOT/"data"/name).exists() and last < read_inputs(name)[-1][key]:
                raise ValueError(f"New {name} ends before the saved snapshot.")
    else:
        eia, jodi = read_inputs("eia_weekly.csv"),read_inputs("jodi_monthly.csv")
    weeks, months = weekly_metrics(eia),monthly_metrics(eia,jodi)
    note = commentary(weeks,months)
    weekly_csv,monthly_csv = csv_text(weeks,WEEK_COLUMNS),csv_text(months,MONTH_COLUMNS)
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        stage = Path(tmp)
        (stage/"data").mkdir(); (stage/"docs").mkdir()
        pdf = stage/"docs/market-note.pdf"
        write_pdf(pdf,weeks,months,note)
        payload = dict(weeks=weeks,months=months,note=note,weeklyCsv=weekly_csv,monthlyCsv=monthly_csv)
        html = (ROOT/"dashboard.html.in").read_text(encoding="utf-8")
        html = opening_view(html,weeks,months,note)
        html = html.replace("@@DATA@@",json.dumps(payload,allow_nan=False,separators=(",",":")).replace("<","\\u003c"))
        html = html.replace("@@JS@@",(ROOT/"dashboard.js").read_text(encoding="utf-8"))
        html = html.replace("@@PDF@@",base64.b64encode(pdf.read_bytes()).decode("ascii"))
        (stage/"docs/index.html").write_text(html,encoding="utf-8")
        (stage/"data/weekly_metrics.csv").write_text(weekly_csv,encoding="utf-8")
        (stage/"data/monthly_intake.csv").write_text(monthly_csv,encoding="utf-8")
        if update:
            (stage/"data/eia_weekly.csv").write_text(csv_text(eia),encoding="utf-8")
            (stage/"data/jodi_monthly.csv").write_text(csv_text(jodi),encoding="utf-8")
            (stage/"data/vintage.json").write_text(json.dumps(meta,indent=2)+"\n",encoding="utf-8")
        # Stage all outputs before replacing the previous working edition.
        for subdir in ("data","docs"):
            (ROOT/subdir).mkdir(exist_ok=True)
            for path in sorted((stage/subdir).iterdir(), key=lambda p:p.name=="index.html"):
                path.replace(ROOT/subdir/path.name)
    print(f'{len(weeks)} benchmarked weeks through {weeks[-1]["week"]}. {len(months)} JODI months through {months[-1]["month"]}.')
    print("Open docs/index.html or docs/market-note.pdf.")

if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group()
    group.add_argument("--refresh",action="store_true",help="Download fresh EIA and JODI data.")
    group.add_argument("--source-dir",type=Path,help="Read two official EIA XLS files and annual JODI primary CSVs from a local folder.")
    args=parser.parse_args()
    try:
        build(args.refresh,args.source_dir)
    except (OSError,ValueError,KeyError,ImportError) as err:
        parser.exit(1,f"Build stopped: {err}\n")
