# U.S. crude monitor

A small Python research project by Adam Poracchia. It asks how much U.S. commercial crude is available relative to the recent pace of refinery processing, and how that cover compares with the same season in the previous five years.

**Open the dashboard** by double-clicking `docs/index.html` in a modern browser. It works offline, including the period controls, tooltips, data exports and downloadable one-page market note. The standalone PDF is `docs/market-note.pdf`.

## Reproduce the analysis

From this directory, on macOS or Linux with Python 3.9 or newer, set up a local environment once.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python build.py
```

To rebuild from current public data, run `python build.py --refresh`. The script reads the two EIA XLS files and follows JODI’s annual primary CSV download links. No API keys are required. A normal build uses the saved extracts, even without internet access. After either build, reopen the HTML file.

For a manual import, download both EIA workbooks and the two most recent JODI annual **Extended Primary** CSVs into a dedicated directory. Keep their original filenames. Run `python build.py --source-dir /path/to/downloads`. The script verifies the EIA series IDs, checks the calendar and stages outputs before installing the new edition.

## Published sources

| Input | Source and unit | Role |
| --- | --- | --- |
| U.S. commercial crude ending stocks | EIA WCESTUS1, thousand barrels, Friday ending | Stock numerator, excludes the Strategic Petroleum Reserve |
| U.S. crude inputs to refiners | EIA WCRRIUS2, thousand barrels per day, week ending Friday | Four-week trailing mean in the denominator |
| U.S. crude refinery intake | JODI-Oil Extended Primary, thousand barrels per day, calendar month | Compare a monthly observation with a day-weighted estimate from weekly EIA flows |

- [EIA commercial stocks](https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s=WCESTUS1&f=W)
- [EIA crude runs](https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s=WCRRIUS2&f=W)
- [EIA published days of supply for a spot check](https://www.eia.gov/dnav/pet/PET_SUM_SNDW_A_EPC0_VSD_DAYS_W.htm)
- [JODI annual CSVs](https://www.jodidata.org/oil/database/data-downloads.aspx) and [field definitions](https://www.jodidata.org/_resources/files/downloads/oil-data/jodi-oil-wdb-item-names-ver2017.pdf)

## Method

1. Convert weekly inputs from thousands to millions. For each Friday, divide end-of-week commercial stocks (million barrels) by the mean U.S. refinery crude input rate (million barrels per day) over that week and the preceding three. The result is in days.
2. Match each eligible week to the same ISO week in each of the prior five ISO years. For ISO week 53 in a reference year with 52 weeks, use its final Friday. For every matched Friday, calculate cover using that date’s own stocks and four-week runs. Report the minimum, arithmetic mean and maximum of the five ratios. This is a project-specific calendar alignment. The range is descriptive and has five observations.
3. Keep JODI’s monthly rate at its published frequency. Select `US / CRUDEOIL / REFINOBS / KBD`. Preserve the provider’s assessment code. For comparison, assign each EIA weekly run rate to the seven calendar days ending on its Friday. Average the daily estimates in each complete calendar month. This assumes an even run rate within a reporting week. An incomplete EIA calendar month has an empty comparator.
4. Generate the two seasonal charts, monthly chart, downloadable CSVs and market brief. The latest raw and derived files are identified in `data/vintage.json`. Historical comparisons use the editions downloaded together, so a refreshed edition can reflect revisions. This dataset is suitable for descriptive analysis. A historical trading backtest would require the information and publication dates available at each point in time.

## Files

| File | Contents |
| --- | --- |
| `sources.py` | Downloads and parses public files, validates source identifiers, filters JODI |
| `analysis.py` | Weekly cover, seasonal reference dates and monthly alignment |
| `market_note.py` | Computes the narrative and draws a one-page vector PDF |
| `build.py` | Loads inputs, runs the calculations and writes deliverables |
| `preview.py` | Pre-render the opening charts and readings for previews without JavaScript |
| `dashboard.html.in`, `dashboard.js` | Dashboard layout, chart interaction and CSV export |
| `data/eia_weekly.csv`, `data/jodi_monthly.csv` | Source-unit extracts used for offline reproduction |
| `data/weekly_metrics.csv` | Weekly stock, runs, four-week runs, cover, five-year bands and exact comparator dates |
| `data/monthly_intake.csv` | JODI observed and EIA calendar-weighted monthly rates, both in million barrels/day |
| `docs/` | Ready-to-publish dashboard and PDF |

## Publish

Upload the contents of this project directory to a public GitHub repository. In Settings → Pages, select **Deploy from a branch**, **main**, **/docs**, then save. Put the resulting Pages URL on the CV. Alternatively, deploy the built `docs` directory with Netlify Drop. After a refresh, redeploy the updated files. [GitHub Pages instructions](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site) · [Netlify instructions](https://docs.netlify.com/manage/projects/add-new-project/)
