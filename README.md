# On Record

**Is your city getting hotter?** Pick one of 1,300+ cities and get a one-line answer, one chart and three everyday
facts: the 1970s against the last ten years, how much longer summer now lasts, and how the city compares with any other
(`?vs=<city>` keeps the pair in the link). Then three things to know and what helps most. That is the whole site.

Live: https://agoshbaranwal.github.io/on-record/

## How it is built

Plain HTML, one page per city, written by Python. No framework, no tracking, no live weather calls.

| Step | File | What it does |
|---|---|---|
| 1 | `tools/cities.py` | chooses the cities from GeoNames |
| 2 | `tools/fetch.py` | reads ERA5 hourly temperature and dew point (1950 on) from Open-Meteo's public S3 bucket |
| 3 | `tools/bake.py` | reduces it to the few numbers a page shows: `data/record.json` |
| 4 | `tools/build.py` | writes `index.html`, `city/*/index.html`, `data/cities.json`, the sitemap |
| 5 | `tools/og.py` | draws a link preview per city |

Changing words or design: edit `tools/build.py` (text), `site/app.css`, `site/app.js`, then run
`python3 tools/build.py`. Steps 1 to 3 and 5 run once a year on GitHub (`.github/workflows/data.yml`, 20 January, or by
hand from the Actions tab).

## Rules for the content

- One question per page, answered in the first line. If a new idea is not essential, it does not go on.
- Everyday words and round numbers: "days above 35 °C", never percentiles.
- A city that hardly warmed is told so just as plainly.
- Bright, light and calm. No fear, no guilt.
- Every number is counted from the record or links to its source.

## Why ERA5 from S3 and not the Open-Meteo API

The API's default history switches to a different, sharper weather model from 2017, which adds a false jump to any
then-and-now comparison (checked 19 Dec 2026 against 24 cities). The `copernicus_era5` files are one model throughout.

## Sources and licences

ERA5: Copernicus Climate Change Service / ECMWF, via Open-Meteo (CC BY 4.0). City names: GeoNames (CC BY 4.0).
Typeface: Figtree (SIL Open Font License). The earlier version of this site is in the git history before December 2026.
