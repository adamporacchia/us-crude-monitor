"""Read published EIA workbooks and the two most recent JODI primary annual CSVs."""
import csv
import io
import math
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen

EIA = "https://www.eia.gov/dnav/pet/hist_xls/"
JODI = "https://www.jodidata.org/oil/database/data-downloads.aspx"
START = date(2017, 12, 1)

def fetch(url):
    request = Request(url, headers={"User-Agent": "US-Crude-Monitor/1.0 research"})
    with urlopen(request, timeout=75) as response:
        return response.read()

class PrimaryLinks(HTMLParser):
    """Follow JODI's current links, including its differently named year-to-date file."""
    def __init__(self):
        super().__init__()
        self.years = {}

    def handle_starttag(self, tag, attrs):
        if tag != "a":
            return
        link = urljoin(JODI, dict(attrs).get("href", ""))
        path = urlsplit(link).path.lower()
        if "/annual-csv/primary/" in path and path.endswith(".csv"):
            year = Path(path).stem[-4:]
            if year.isdigit():
                self.years[int(year)] = link

def eia_series(content, series_id):
    import xlrd
    book = xlrd.open_workbook(file_contents=content)
    sheet = book.sheet_by_name("Data 1")
    if sheet.cell_value(1, 1) != series_id:
        raise ValueError(f"Unexpected source key in {series_id}")
    readings = {}
    for index in range(3, sheet.nrows):
        serial, value = sheet.row_values(index)[:2]
        if not isinstance(serial, (int, float)):
            continue
        day = xlrd.xldate_as_datetime(serial, book.datemode).date()
        if day < START:
            continue
        if day in readings or day.weekday() != 4 or not isinstance(value, (float, int)) or not math.isfinite(value) or value <= 0:
            raise ValueError(f"Invalid {series_id} reading for {day}")
        readings[day] = int(value)
    if not readings:
        raise ValueError(f"Empty workbook: {series_id}")
    return readings

def jodi_records(content):
    for row in csv.DictReader(io.StringIO(content.decode("utf-8-sig"))):
        key = tuple(row[k] for k in ("REF_AREA", "ENERGY_PRODUCT", "FLOW_BREAKDOWN", "UNIT_MEASURE"))
        if key != ("US", "CRUDEOIL", "REFINOBS", "KBD"):
            continue
        try:
            rate = float(row["OBS_VALUE"])
        except ValueError:  # Official files use symbols for unavailable observations.
            continue
        if math.isfinite(rate) and rate > 0:
            yield dict(month=row["TIME_PERIOD"], intake_kbd=rate, assessment=row["ASSESSMENT_CODE"])

def collect(local=None):
    def workbook(code):
        name = code + "w.xls"
        data = (local/name).read_bytes() if local else fetch(EIA + name)
        return eia_series(data, code)

    stocks, runs = workbook("WCESTUS1"), workbook("WCRRIUS2")
    if set(stocks) != set(runs):
        raise ValueError("The two EIA series cover different dates. Retry after both are updated.")
    weekly = [dict(week=d.isoformat(), stocks_kb=stocks[d], runs_kbd=runs[d]) for d in sorted(stocks)]
    if local:
        files = sorted(local.glob("*.csv"))
        contents = (p.read_bytes() for p in files)
        origins = [p.name for p in files]
    else:
        parser = PrimaryLinks()
        parser.feed(fetch(JODI).decode("utf-8", errors="replace"))
        years = sorted(parser.years)[-2:]
        if len(years) != 2:
            raise ValueError("Could not find two annual primary files. Use --source-dir.")
        origins = [parser.years[y] for y in years]
        contents = (fetch(url) for url in origins)
    monthly = sorted((row for content in contents for row in jodi_records(content)), key=lambda r:r["month"])
    periods = [r["month"] for r in monthly]
    if len(periods) < 12 or len(set(periods)) != len(periods):
        raise ValueError("Expected two annual JODI files and at least twelve distinct months.")
    meta = dict(retrieved_on=date.today().isoformat(), eia_through=weekly[-1]["week"],
                jodi_through=periods[-1], eia_base=EIA, jodi_page=JODI, jodi_files=origins)
    return weekly, monthly, meta
