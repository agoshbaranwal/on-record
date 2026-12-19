#!/usr/bin/env python3
"""Step 2 — daily weather for every city, 1950 to the last full year, from ERA5 (Copernicus/ECMWF)
as Open-Meteo publishes it on public S3 (s3://openmeteo/data/copernicus_era5). Hourly values are read
for one 28 km cell per city, corrected for the city's height (0.65 C per 100 m, as Open-Meteo does),
and reduced to daily high, low and mean by the city's own standard time. Dew point is read for the two
decades the page compares. Resumable: one .npy per source file in work/raw; --part=i/n splits the
work across machines (.github/workflows/data.yml runs ten).

  pip install omfiles s3fs numpy ; python tools/fetch.py
"""
import concurrent.futures as cf, datetime as dt, json, pathlib, sys, time, zoneinfo
import fsspec, numpy as np
from omfiles import OmFileReader
ROOT = pathlib.Path(__file__).resolve().parent.parent
WORK = ROOT / "work"; RAW = WORK / "raw"; RAW.mkdir(parents=True, exist_ok=True)
S3 = "openmeteo/data/copernicus_era5/"
C = json.loads((WORK / "cities.json").read_text())
LAST = int(next((a for a in sys.argv[1:] if a.isdigit()), dt.date.today().year - 1))
fs = fsspec.filesystem("s3", anon=True, config_kwargs={"max_pool_connections": 128, "retries": {"max_attempts": 8}})

el = OmFileReader(fs.open(S3 + "static/HSURF.om", "rb"))[:, :]
def cell(c):
    """nearest LAND cell, preferring one at the city's own height when its neighbours differ a lot"""
    i, j = int(round((c["la"] + 90) / .25)), int(round((c["lo"] + 180) / .25)) % 1440
    best = None
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            a, b = min(720, max(0, i + di)), (j + dj) % 1440; h = float(el[a, b])
            if h <= -900: continue
            d = ((c["la"] + 90) / .25 - a) ** 2 + (((c["lo"] + 180) / .25 - b + 720) % 1440 - 720) ** 2
            score = d + (abs(h - c["alt"]) / 250) ** 2
            if best is None or score < best[0]: best = (score, a, b, h)
    return best
P = [cell(c) for c in C]
keep = [k for k, p in enumerate(P) if p]
print(len(C), "cities,", len(C) - len(keep), "with no land cell:", [C[k]["s"] for k in range(len(C)) if not P[k]])
C = [C[k] for k in keep]; P = [P[k] for k in keep]
for c, p in zip(C, P): c["i"], c["j"], c["gh"] = p[1], p[2], round(p[3])
(WORK / "cities.json").write_text(json.dumps(C, ensure_ascii=False, indent=0))
PTS = [(c["i"], c["j"]) for c in C]
def std_offset(tz):
    """the zone's standard (non-summer) offset in whole hours: the same clock all year, every year"""
    z = zoneinfo.ZoneInfo(tz); o = [dt.datetime(2025, m, 1, tzinfo=z) for m in (1, 7)]
    return round(min((x.utcoffset() - (x.dst() or dt.timedelta(0))).total_seconds() for x in o) / 3600)
OFF = np.array([std_offset(c["tz"]) for c in C])
def hourly(var, name, n):
    A = np.full((len(PTS), n), np.nan, np.float32)
    def part(ix):
        for attempt in range(6):
            try:
                with fs.open(S3 + "%s/%s.om" % (var, name), "rb", block_size=2 ** 16, cache_type="none") as f:
                    r = OmFileReader(f)
                    for k in ix:
                        if np.isnan(A[k]).all(): v = r[PTS[k][0], PTS[k][1], :]; A[k, :len(v)] = v[:n]
                return
            except Exception:
                if attempt == 5: raise
                time.sleep(2 * (attempt + 1))
    W = 24; order = sorted(range(len(PTS)), key=lambda k: PTS[k])
    with cf.ThreadPoolExecutor(W) as ex: list(ex.map(part, [order[w::W] for w in range(W)]))
    return A
def read(var, name, n):
    out = RAW / ("%s_%s.npy" % (var, name))
    if out.exists(): return
    A = hourly(var, name, n)
    if name.startswith("year_"):
        # local days. The few hours that fall over the year's edge join the nearest day: one day a year.
        N = n // 24; D = np.empty((len(PTS), 3, N), np.float32)
        for o in np.unique(OFF):
            k = np.where(OFF == o)[0]; day = np.clip((np.arange(n) + o) // 24, 0, N - 1)
            st = np.flatnonzero(np.r_[True, day[1:] != day[:-1]]); cnt = np.diff(np.r_[st, n])
            D[k, 0] = np.maximum.reduceat(A[k], st, axis=1); D[k, 1] = np.minimum.reduceat(A[k], st, axis=1)
            D[k, 2] = np.add.reduceat(A[k], st, axis=1) / cnt
        A = D
    np.save(out, np.where(np.isnan(A), -32768, np.round(A * 100)).astype(np.int16))
def jobs():
    for y in range(1950, min(LAST, 2021) + 1):
        n = 8784 if y % 4 == 0 else 8760
        yield "temperature_2m", "year_%d" % y, n
        if 1970 <= y <= 1979 or y >= LAST - 9: yield "dew_point_2m", "year_%d" % y, n
    if LAST > 2021:
        a = int(dt.datetime(2021, 12, 31, tzinfo=dt.timezone.utc).timestamp() // 3600) // 504
        b = int(dt.datetime(LAST + 1, 1, 1, 12, tzinfo=dt.timezone.utc).timestamp() // 3600) // 504
        for k in range(a, b + 1):
            yield "temperature_2m", "chunk_%d" % k, 504
            yield "dew_point_2m", "chunk_%d" % k, 504
part_i, part_n = map(int, next((a.split("=")[1] for a in sys.argv if a.startswith("--part=")), "0/1").split("/"))
J = [j for k, j in enumerate(jobs()) if k % part_n == part_i]; t = time.time()
for k, j in enumerate(J):
    read(*j); print("%d/%d %s %s  %.0f s" % (k + 1, len(J), j[0], j[1], time.time() - t), flush=True)
