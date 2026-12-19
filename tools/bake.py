#!/usr/bin/env python3
"""Step 3 — turn the daily weather into the few numbers a page shows. Writes data/record.json.

Then = 1970-1979. Now = the last ten full years. Every number is a plain count or average:
  year   average temperature of each year, as a difference from the 1970s average
  d      now minus then, in C
  hot    days a year whose high passes a round number (30, 35 C...; 85, 95 F... for Fahrenheit readers)
  night  nights a year that never drop below a round number
  frost  nights a year at or below 0 C      (cold places)
  cold   nights a year that drop below a round number (mild places with neither frost nor mugginess)
  season how long the warm season lasts: the warmest 91 days of an average 1970s year set the mark, and
         "now" is every day of an average recent year at least that warm. [first, last] day for then and
         now (0 = 1 January). Only for places with one clear warm season, not the near-seasonless tropics
  humid  days a year with an average dew point of 21 or 24 C, the "muggy" of weather apps (hot places)
"""
import datetime as dt, json, pathlib, sys
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent; WORK = ROOT / "work"; RAW = WORK / "raw"
C = json.loads((WORK / "cities.json").read_text()); LAST = int(sys.argv[1]) if len(sys.argv) > 1 else dt.date.today().year - 1
sys.path.insert(0, str(ROOT / "tools"))
import zoneinfo
def std_offset(tz):
    z = zoneinfo.ZoneInfo(tz); o = [dt.datetime(2025, m, 1, tzinfo=z) for m in (1, 7)]
    return round(min((x.utcoffset() - (x.dst() or dt.timedelta(0))).total_seconds() for x in o) / 3600)
OFF = np.array([std_offset(c["tz"]) for c in C]); N = len(C)
def load(p):
    a = np.load(p).astype(np.float32); a[a < -30000] = np.nan; return a / 100
def days(y): return 366 if y % 4 == 0 else 365
def series(var, years):
    """{year: (N, 3, days) high, low, mean}"""
    out = {y: load(RAW / ("%s_year_%d.npy" % (var, y))) for y in years if y <= 2021}
    late = [y for y in years if y > 2021]
    if late:
        ks = sorted(int(p.stem.split("_")[-1]) for p in RAW.glob(var + "_chunk_*.npy"))
        assert ks == list(range(ks[0], ks[-1] + 1)), "gap in chunks"
        H = np.concatenate([load(RAW / ("%s_chunk_%d.npy" % (var, k))) for k in ks], axis=1); h0 = ks[0] * 504
        for y in late:
            D = np.empty((N, 3, days(y)), np.float32); s = int(dt.datetime(y, 1, 1, tzinfo=dt.timezone.utc).timestamp() // 3600) - h0
            for o in np.unique(OFF):
                k = np.where(OFF == o)[0]; a = s - o; B = H[k, a:a + 24 * days(y)].reshape(len(k), days(y), 24)
                D[k, 0], D[k, 1], D[k, 2] = B.max(2), B.min(2), B.mean(2)
            out[y] = D
    return out
THEN, NOW = range(1970, 1980), range(LAST - 9, LAST + 1)
T = series("temperature_2m", range(1950, LAST + 1)); W = series("dew_point_2m", list(THEN) + list(NOW))
lift = np.array([(c["gh"] - c["alt"]) * .0065 for c in C], np.float32)[:, None, None]      # the city's height, not the cell's
for y in T: T[y] = T[y] + lift
bad = [C[k]["s"] for k in range(N) if any(np.isnan(T[y][k]).any() for y in T)]
assert not bad, ("holes", len(bad), bad[:5])
ann = np.stack([T[y][:, 2].mean(1) for y in T], 1)                                        # (N, years)
Y = list(T); i70 = [Y.index(y) for y in THEN]; inow = [Y.index(y) for y in NOW]
def rate(f, A, yrs): return np.mean([f(A[y]) for y in yrs], axis=0)
hi, lo = {"t": np.stack([np.concatenate([T[y][k, 0] for y in THEN]) for k in range(N)]), "n": np.stack([np.concatenate([T[y][k, 0] for y in NOW]) for k in range(N)])}, {"t": np.stack([np.concatenate([T[y][k, 1] for y in THEN]) for k in range(N)]), "n": np.stack([np.concatenate([T[y][k, 1] for y in NOW]) for k in range(N)])}
dew = {"t": np.stack([np.concatenate([W[y][k, 2] for y in THEN]) for k in range(N)]), "n": np.stack([np.concatenate([W[y][k, 2] for y in NOW]) for k in range(N)])}
def climate(yrs):
    """the average year, day by day, smoothed over 31 days"""
    D = np.stack([T[y][:, 2, :365] for y in yrs]).mean(0); P = np.concatenate([D[:, -15:], D, D[:, :15]], 1); k = np.ones(31) / 31
    return np.stack([np.convolve(p, k, "valid") for p in P])
CT, CN = climate(THEN), climate(NOW)
def season(k):
    if CT[k].max() - CT[k].min() < 8: return None
    mark = np.sort(CT[k])[::-1][90]; out = []
    for m in (CT[k] >= mark, CN[k] >= mark):
        a, z = np.flatnonzero(m & ~np.roll(m, 1)), np.flatnonzero(m & ~np.roll(m, -1))
        if len(a) != 1 or m.sum() > 160: return None
        out.append([int(a[0]), int(z[0]), int(m.sum())])
    return out
def c2f(x): return x * 9 / 5 + 32
def pick(A, k, f, below=False):
    """the round number people would quote: passed on roughly 10 to 120 days a year, as near 40 as it gets"""
    t, n = (c2f(A["t"][k]), c2f(A["n"][k])) if f else (A["t"][k], A["n"][k])
    best = None
    for step, pen in ((5, 0), (1, 1.2)):
        for x in range(int(np.floor(t.min() / 5) * 5), int(n.max()) + 1, step):
            a, b = (float((t < x).sum()) / 10, float((n < x).sum()) / 10) if below else (float((t >= x).sum()) / 10, float((n >= x).sum()) / 10)
            m = (a + b) / 2
            if m < 3 or m > 250: continue
            s = abs(np.log(m / 40)) + pen
            if best is None or s < best[0] - 1e-9: best = (s, x, round(a), round(b))
    return list(best[1:]) if best else None
R = []
PLAIN = set(map(chr, range(32, 0x100))) | set("’ąĄćĆčČďĎđĐęĘěĚğĞıİłŁńŃňŇőŐřŘśŚšŠşŞșȘťŤțȚůŮűŰźŹżŻžŽ")
for k, c in enumerate(C):
    base = ann[k, i70].mean(); r = {x: c[x] for x in ("s", "n", "a", "o", "c", "cc", "tz", "pop")}
    if not set(r["n"]) <= PLAIN: r["n"] = r["a"]      # "Al Aḩmadī" is a map-maker's spelling; "Al Ahmadi" is a reader's
    r["la"], r["lo"] = round(c["la"], 2), round(c["lo"], 2)
    r["d"] = round(float(ann[k, inow].mean() - base), 2); r["year"] = [round(float(v - base), 2) for v in ann[k]]
    r["avg"] = [round(float(base), 1), round(float(ann[k, inow].mean()), 1)]
    r["hot"], r["hotF"], r["night"], r["nightF"] = pick(hi, k, 0), pick(hi, k, 1), pick(lo, k, 0), pick(lo, k, 1)
    ft, fn = (lo["t"][k] <= 0).sum() / 10, (lo["n"][k] <= 0).sum() / 10
    if ft >= 8: r["frost"] = [round(ft), round(fn)]
    for x in (24, 21):
        a, b = (dew["t"][k] >= x).sum() / 10, (dew["n"][k] >= x).sum() / 10
        if 8 <= (a + b) / 2 <= 320: r["humid"] = [x, round(a), round(b)]; break
    if "frost" not in r and "humid" not in r: r["cold"], r["coldF"] = pick(lo, k, 0, True), pick(lo, k, 1, True)
    # the same yardstick everywhere, for comparing two cities: days above 30 C / 85 F, nights above 20 C / 70 F
    r["same"] = [[round(float((c2f(A[w][k]) if f else A[w][k]).__ge__(x).sum()) / 10) for w in "tn"] for A, x, f in ((hi, 30, 0), (hi, 85, 1), (lo, 20, 0), (lo, 70, 1))]
    if season(k): r["season"] = season(k)
    R.append(r)
out = {"then": "1970s", "now": [NOW[0], LAST], "y0": 1950, "cities": R}
(ROOT / "data").mkdir(exist_ok=True); (ROOT / "data" / "record.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
d = np.array([r["d"] for r in R]); print(N, "cities; warmer", int((d > 0).sum()), " >=0.4", int((d >= .4).sum()), " .15-.4", int(((d >= .15) & (d < .4)).sum()), " flat", int((abs(d) < .15).sum()), " cooler", int((d <= -.15).sum()), " median %.2f" % np.median(d))
for s in ("london", "delhi", "lucknow", "mumbai", "new-york", "madrid", "sydney", "lagos", "jakarta", "moscow"):
    for r in R:
        if r["s"] == s: print(s, r["d"], r["avg"], "hot", r["hot"], r["hotF"], "night", r["night"], "frost", r.get("frost"), "humid", r.get("humid"))
