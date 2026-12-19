#!/usr/bin/env python3
"""Step 1 — choose the cities. GeoNames cities15000 (CC BY 4.0): every country's capital and biggest
cities, more of them where more readers are likely. Writes work/cities.json.

  python tools/cities.py <folder with cities15000.txt, countryInfo.txt, admin1CodesASCII.txt>
"""
import collections, json, math, pathlib, re, sys, unicodedata
G = pathlib.Path(sys.argv[1]); ROOT = pathlib.Path(__file__).resolve().parent.parent
WORK = ROOT / "work"; WORK.mkdir(exist_ok=True)
PER = {"IN": 80, "US": 90, "GB": 30, "CA": 25, "AU": 15, "DE": 20, "FR": 20, "ES": 20, "IT": 20, "BR": 30, "MX": 25,
       "PK": 20, "BD": 15, "NG": 20, "ID": 25, "PH": 20, "ZA": 12, "JP": 25, "CN": 40, "TR": 15, "RU": 25, "NL": 10,
       "PL": 12, "KR": 10, "EG": 12, "AR": 12, "CO": 12, "IR": 12, "VN": 12, "TH": 8, "UA": 8, "SA": 8, "MY": 10,
       "IE": 5, "NZ": 6, "PT": 6, "CH": 6, "SE": 6, "BE": 5, "AT": 5, "NO": 4, "DK": 4, "FI": 5, "GR": 5, "KE": 6}
NAME = {"USA": "United States", "Democratic Republic of the Congo": "DR Congo", "Republic of the Congo": "Congo"}
country = {}
for l in (G / "countryInfo.txt").read_text(encoding="utf-8").splitlines():
    if l and not l.startswith("#"):
        f = l.split("\t"); country[f[0]] = NAME.get(f[4], f[4])
region = {}
for l in (G / "admin1CodesASCII.txt").read_text(encoding="utf-8").splitlines():
    f = l.split("\t"); region[f[0]] = f[1]
def km(a, b):
    p = math.pi / 180
    h = math.sin((b["la"] - a["la"]) * p / 2) ** 2 + math.cos(a["la"] * p) * math.cos(b["la"] * p) * math.sin((b["lo"] - a["lo"]) * p / 2) ** 2
    return 12742 * math.asin(min(1, math.sqrt(h)))
by = collections.defaultdict(list)
for l in (G / "cities15000.txt").read_text(encoding="utf-8").splitlines():
    f = l.split("\t")
    if f[7] in ("PPLX", "PPLH", "PPLQ", "PPLW") or f[8] not in country: continue
    if int(f[14]) < 10000: continue          # a 28 km weather grid has nothing to say about a village
    by[f[8]].append({"n": f[1], "a": f[2], "la": float(f[4]), "lo": float(f[5]), "cc": f[8], "pop": int(f[14]),
                     "alt": int(f[15] or f[16] or 0) if (f[15] or f[16]) else 0, "tz": f[17], "cap": f[7] == "PPLC",
                     "r": region.get(f[8] + "." + f[10], "")})
out = []
for cc, L in by.items():
    L.sort(key=lambda c: -c["pop"]); keep = []
    for i, c in enumerate(L):
        if not (i == 0 or c["cap"] or (len(keep) < PER.get(cc, 4) and c["pop"] >= 100000)): continue
        if any(km(c, k) < 18 for k in keep) and not c["cap"]: continue     # a suburb of one we already have
        keep.append(c)
    out += keep
def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")
seen = {}
for c in sorted(out, key=lambda c: -c["pop"]):
    s = slug(c["a"]) or slug(c["n"])
    if s in seen: s = s + "-" + slug(c["r"] if c["cc"] == seen[s] else country[c["cc"]])
    assert s and s not in seen, (s, c); seen[s] = c["cc"]; c["s"] = s; c["c"] = country[c["cc"]]
out.sort(key=lambda c: -c["pop"])
(WORK / "cities.json").write_text(json.dumps(out, ensure_ascii=False, indent=0))
print(len(out), "cities,", len({c["cc"] for c in out}), "countries"); print([c["s"] for c in out[:30]]); print([c["s"] for c in out if "-" in c["s"]][-12:])
