#!/usr/bin/env python3
"""Step 1 — choose the cities. GeoNames cities15000 (CC BY 4.0): every country's capital and biggest
cities, more of them where more readers are likely. Writes work/cities.json.

  python tools/cities.py <folder with cities15000.txt, countryInfo.txt, admin1CodesASCII.txt>
"""
import collections, json, math, pathlib, re, sys, unicodedata
G = pathlib.Path(sys.argv[1]); ROOT = pathlib.Path(__file__).resolve().parent.parent
WORK = ROOT / "work"; WORK.mkdir(exist_ok=True)
PER = {"IN": 110, "US": 115, "GB": 45, "CA": 28, "AU": 18, "DE": 28, "FR": 24, "ES": 28, "IT": 24, "BR": 32, "MX": 30,
       "PK": 20, "BD": 14, "NG": 20, "ID": 28, "PH": 22, "ZA": 12, "JP": 28, "CN": 45, "TR": 16, "RU": 25, "NL": 12,
       "PL": 14, "KR": 10, "EG": 10, "AR": 14, "CO": 12, "IR": 12, "VN": 12, "TH": 10, "UA": 10, "SA": 10, "MY": 12,
       "IE": 6, "NZ": 8, "PT": 8, "CH": 8, "SE": 8, "BE": 7, "AT": 7, "NO": 6, "DK": 5, "FI": 6, "GR": 7, "KE": 7,
       "NP": 6, "LK": 6, "AE": 4, "IL": 5, "CZ": 5, "HU": 5, "RO": 8, "CL": 8, "PE": 8, "EC": 6, "MA": 9, "TN": 5}
# parts of a bigger city, or a village carrying a district's population
SKIP = {"New Delhi", "The Bronx", "Brooklyn", "Queens", "Manhattan", "Staten Island", "Bexley", "Najafgarh", "Narela", "Bao'an", "Kanayannur", "Budta", "Wuzhong"}
# places readers look for that the ranking below leaves out
ALSO = {("IN", "Panaji"), ("IN", "Shimla"), ("IN", "Gangtok"), ("IN", "Leh"), ("IN", "Imphal"), ("IN", "Shillong"), ("IN", "Dehradun"), ("IN", "Udaipur"), ("IN", "Mangaluru"),
        ("US", "Savannah"), ("US", "Charleston"), ("GB", "York"), ("GB", "Bath"), ("GB", "Exeter"), ("GB", "Oxford"), ("GB", "Cambridge"), ("GB", "Aberdeen"), ("GB", "Norwich"), ("AU", "Darwin"), ("AU", "Cairns"), ("AU", "Alice Springs"),
        ("IT", "Venice"), ("IE", "Galway"), ("LK", "Kandy"), ("NP", "Pokhara"), ("TH", "Chiang Mai"), ("TH", "Phuket"), ("MX", "Oaxaca"), ("MX", "Guadalajara"), ("PH", "Baguio"), ("ID", "Yogyakarta"), ("CH", "Zuerich"),
        ("ES", "San Sebastian"), ("DE", "Freiburg"), ("MY", "George Town"), ("SA", "Mecca"), ("SA", "Medina"), ("BD", "Sylhet"), ("BD", "Chattogram"), ("KE", "Kisumu"), ("AR", "Mendoza"), ("BR", "Florianopolis")}
# the name an English reader uses, and older names people still type
CALL = {"New York City": "New York", "Washington": "Washington, D.C.", "Köln": "Cologne", "Sevilla": "Seville", "Makkah": "Mecca", "Madinah": "Medina",
        "León de los Aldama": "León", "Santiago de Querétaro": "Querétaro", "Victoria de Durango": "Durango", "Acapulco de Juárez": "Acapulco",
        "Xalapa de Enríquez": "Xalapa", "Quezon City": "Quezon City", "Sholapur": "Solapur", "Frankfurt am Main": "Frankfurt"}
OLD = {"Mumbai": "Bombay", "Kolkata": "Calcutta", "Chennai": "Madras", "Bengaluru": "Bangalore", "Prayagraj": "Allahabad", "Mysuru": "Mysore", "Kochi": "Cochin",
       "Thiruvananthapuram": "Trivandrum", "Hubballi": "Hubli", "Puducherry": "Pondicherry", "Vadodara": "Baroda", "Gurugram": "Gurgaon", "Mangaluru": "Mangalore",
       "Belagavi": "Belgaum", "Visakhapatnam": "Vizag", "Varanasi": "Banaras Benares", "Tiruchirappalli": "Trichy", "Coimbatore": "Kovai", "Kalaburagi": "Gulbarga", "Delhi": "New Delhi",
       "Chattogram": "Chittagong", "Gqeberha": "Port Elizabeth", "Ho Chi Minh City": "Saigon", "Yangon": "Rangoon", "Kyiv": "Kiev", "New York": "NYC New York City",
       "Los Angeles": "LA", "San Francisco": "SF", "Beijing": "Peking", "Guangzhou": "Canton", "Mexico City": "CDMX Ciudad de Mexico", "Cologne": "Koln", "Panaji": "Goa", "Seville": "Sevilla",
       "Munich": "Munchen", "Rome": "Roma", "Milan": "Milano", "Florence": "Firenze", "Venice": "Venezia", "Naples": "Napoli", "Turin": "Torino", "Lisbon": "Lisboa", "Geneva": "Geneve",
       "Vienna": "Wien", "Prague": "Praha", "Warsaw": "Warszawa", "Moscow": "Moskva", "Copenhagen": "Kobenhavn", "Athens": "Athina", "Astana": "Nur-Sultan", "Denpasar": "Bali", "Phuket": "Phuket Town"}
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
    if int(f[14]) < 10000 or f[2] in SKIP: continue          # a 28 km weather grid has nothing to say about a village
    by[f[8]].append({"n": f[1], "a": f[2], "la": float(f[4]), "lo": float(f[5]), "cc": f[8], "pop": int(f[14]),
                     "alt": int(f[15] or f[16] or 0) if (f[15] or f[16]) else 0, "tz": f[17], "cap": f[7] == "PPLC", "w": math.log(int(f[14])) + .9 * math.log(2 + f[3].count(",")),
                     "r": region.get(f[8] + "." + f[10], "")})
out = []
for cc, L in by.items():
    # population alone puts villages with a district's head-count above real cities; the number of
    # languages a place has a name in (GeoNames lists them) says which ones people know
    L.sort(key=lambda c: -c["w"]); keep, named = [], set()
    for c in L:                                   # the best-known place of each name in ALSO
        c["must"] = c["cap"] or ((cc, c["a"]) in ALSO and c["a"] not in named); named.add(c["a"])
    for i, c in enumerate(sorted(L, key=lambda c: not c["must"])):
        want = c["must"]
        if not (i == 0 or want or (len(keep) < PER.get(cc, 4) and c["pop"] >= 100000)): continue
        if not want and any(km(c, k) < 16 for k in keep): continue     # a suburb of one we already have
        keep.append(c)
    out += keep
def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")
seen = {}
for c in sorted(out, key=lambda c: -c["pop"]):
    c["n"] = CALL.get(c["n"], c["n"]); c["o"] = OLD.get(c["n"], ""); s = slug(c["n"]) if slug(c["n"]) else slug(c["a"])
    if s in seen: s = s + "-" + slug(c["r"] if c["cc"] == seen[s] else country[c["cc"]])
    assert s and s not in seen, (s, c); seen[s] = c["cc"]; c["s"] = s; c["c"] = country[c["cc"]]; c.pop("w"); c.pop("must")
out.sort(key=lambda c: -c["pop"])
(WORK / "cities.json").write_text(json.dumps(out, ensure_ascii=False, indent=0))
print(len(out), "cities,", len({c["cc"] for c in out}), "countries"); print([c["s"] for c in out[:30]]); print([c["s"] for c in out if "-" in c["s"]][-12:])
