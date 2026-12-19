#!/usr/bin/env python3
"""Step 4 — write the site: index.html, one page per city, the search list. Needs only data/record.json.

  python3 tools/build.py            # everything
  python3 tools/build.py --few      # home + a handful of cities, while designing
"""
import datetime, hashlib, html, json, math, pathlib, shutil, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent; SITE = ROOT / "site"
URL = "https://agoshbaranwal.github.io/on-record/"
REC = json.loads((ROOT / "data" / "record.json").read_text()); C = REC["cities"]; A, B = REC["now"]; Y0 = REC["y0"]
BY = {c["s"]: c for c in C}; e = html.escape
ver = lambda f: f + "?" + hashlib.sha1((SITE / f).read_bytes()).hexdigest()[:8]
MARK = '<svg viewBox="0 0 30 30" aria-hidden="true"><rect x="2" y="17" width="5" height="11" rx="1.6" fill="#2F86DE"/><rect x="9" y="13" width="5" height="15" rx="1.6" fill="#7FB6EE"/><rect x="16" y="8" width="5" height="20" rx="1.6" fill="#FF9E6E"/><rect x="23" y="2" width="5" height="26" rx="1.6" fill="#F0562E"/></svg>'
I = {"mag": '<svg class="mag" viewBox="0 0 20 20" fill="none" stroke="#51657A" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><circle cx="8.5" cy="8.5" r="6"/><path d="m13 13 5 5"/></svg>',
     "geo": '<svg viewBox="0 0 20 20" fill="none" stroke="#14273B" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="10" cy="10" r="5.4"/><circle cx="10" cy="10" r="1.6" fill="#14273B" stroke="none"/><path d="M10 1v3.2M10 15.8V19M1 10h3.2M15.8 10H19"/></svg>',
     "share": '<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 12.5V2M6 5.5 10 1.8l4 3.7M4 9.5H3v8h14v-8h-1"/></svg>'}
def deg(x, f=False): return "%.1f" % (abs(x * (1.8 if f else 1)) + 1e-6)
def both(c, f): return '<span class="c">%s</span><span class="f">%s</span>' % (c, f)
def temp(x): return both(deg(x) + "\u00a0°C", deg(x, True) + "\u00a0°F")
def verdict(d):
    d = math.copysign(round(abs(d) + 1e-6, 1), d)        # judge the number the reader sees
    if d >= .4: return "Yes.", "", "warmer"
    if d >= .2: return "A little.", "", "warmer"
    if d > -.2: return "Not really.", "flat", ""
    return "No.", "cool", "cooler"
def line(c, f=None):
    """the one-sentence answer, plain text in one unit (share text, previews) or HTML in both"""
    w = verdict(c["d"])[2]
    if not w: return "It is about as warm as it was in the 1970s."
    t = temp(c["d"]) if f is None else deg(c["d"], f) + (" °F" if f else " °C")
    return ("It is now <b>%s %s</b> than it was in the 1970s." if f is None else "It is now %s %s than it was in the 1970s.") % (t, w)

def chart(c):
    v = c["year"]; n = len(v); top = max(1.5, max(v) + .05); bot = max(1, -min(v) + .05); H = 100; z = top / (top + bot) * H
    k = H / (top + bot); up, dn = "", ""
    for i, x in enumerate(v):
        if abs(x) * k < .25: x = math.copysign(.25 / k, x or 1)
        h = abs(x) * k; r = "M%g %.1fh.78v%.1fh-.78z" % (round(i + .11, 2), z - h if x > 0 else z, h)
        if x > 0: up += r
        else: dn += r
    m = z - c["d"] * k; w = 10 / n * 100
    dec = ", ".join("%ds %+.1f °C" % (Y0 + a, sum(v[a:a + 10]) / len(v[a:a + 10])) for a in range(0, n, 10))
    sign = "+" if c["d"] >= .05 else "−" if c["d"] <= -.05 else ""
    return f'''<figure class="chart"><div class="plot" tabindex="0" role="img" data-y0="{Y0}" data-v="{json.dumps(v, separators=(",", ":"))}" aria-label="Average temperature in {e(c["n"])} each year since {Y0}, compared with the 1970s. By decade: {dec}.">
<div class="band" style="left:{20 / n * 100:.2f}%;width:{w:.2f}%"><span>1970s</span></div><div class="band last" style="right:0;width:{w:.2f}%"><span>Now <b>{both(sign + deg(c["d"]) + "°", sign + deg(c["d"], True) + "°")}</b></span></div>
<svg viewBox="0 0 {n} {H}" preserveAspectRatio="none" aria-hidden="true"><defs><linearGradient id="u" gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="{z - 1.6 * k:.1f}" y2="{z:.1f}"><stop stop-color="#E23B17"/><stop offset=".55" stop-color="#F77A4B"/><stop offset="1" stop-color="#FFB489"/></linearGradient><linearGradient id="v" gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="{z:.1f}" y2="{z + 1.2 * k:.1f}"><stop stop-color="#9CCBF8"/><stop offset="1" stop-color="#2477CF"/></linearGradient></defs><g class="bars"><path d="{up}" fill="url(#u)"/><path d="{dn}" fill="url(#v)"/></g></svg>
<div class="base" style="top:calc({z:.2f}% - 1px)"></div>
{f'<div class="mean" style="top:calc({m:.2f}% - 2px);width:{w:.2f}%"></div>' if verdict(c["d"])[2] else ""}
<div class="cur" hidden></div><div class="tip" hidden></div></div>
<div class="axis" aria-hidden="true"><span>{Y0}</span><span>1975</span><span>2000</span><span>{B}</span></div><figcaption>Each bar is one year: red is warmer than the 1970s, blue is cooler.</figcaption></figure>'''

def tiles(c):
    def T(title, a, b):
        m = max(a, b, 1)
        return f'<li class="tile"><h3>{title}</h3><p class="row"><span>1970s</span><i style="--w:{a / m:.3f}">{a}</i></p><p class="row now"><span>Now</span><i style="--w:{b / m:.3f}">{b}</i></p></li>'
    def two(x, y, f): # the same idea at a round number in each unit; the two counts differ, so both tiles are written
        if not x or not y: return []
        return [T(f % ("%d\u00a0°C" % x[0]), x[1], x[2]).replace('class="tile"', 'class="tile c"'), T(f % ("%d\u00a0°F" % y[0]), y[1], y[2]).replace('class="tile"', 'class="tile f"')]
    out = two(c.get("hot"), c.get("hotF"), "Days above %s") + two(c.get("night"), c.get("nightF"), "Nights above %s")
    if c.get("frost"): out.append(T("Frosty nights", *c["frost"]))
    elif c.get("humid"): out.append(T("Muggy days", c["humid"][1], c["humid"][2]))
    else: out += two(c.get("cold"), c.get("coldF"), "Nights below %s")
    return "\n".join(out)

def day(k): return (datetime.date(2025, 1, 1) + datetime.timedelta(k)).strftime("%d %B").lstrip("0")
def wheel(c):
    """the year as a circle: how long summer weather lasted then, and lasts now"""
    if not c.get("season"): return ""
    (a0, a1, an), (b0, b1, bn) = c["season"]; n = bn - an; mid = (a0 + an / 2) % 365
    summer = abs(c["la"]) > 23.5 and (181 <= mid <= 243 if c["la"] > 0 else mid <= 59 or mid >= 355)
    what = "Summer weather" if summer else "The hot season"
    head = "%s now lasts %d days %s" % (what, abs(n), "longer" if n > 0 else "shorter") if abs(n) >= 4 else "%s lasts about as long as it did" % what
    def pt(r, d): t = d / 365 * 2 * math.pi - math.pi / 2; return "%.1f %.1f" % (200 + r * math.cos(t), 200 + r * math.sin(t))
    def arc(r, s, k, cl): return f'<path class="{cl}" pathLength="1" d="M{pt(r, s)}A{r} {r} 0 {int(k > 182)} 1 {pt(r, s + k)}"/>'
    mon = "".join('<text x="%s" y="%.0f">%s</text>' % (pt(184, (k + .5) * 365 / 12).split()[0], float(pt(184, (k + .5) * 365 / 12).split()[1]) + 6, m) for k, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()))
    mark = f'<text class="big" x="200" y="214">{"+" if n > 0 else "−" if n < 0 else ""}{abs(n)}</text><text class="sm" x="200" y="242">days</text>'
    return f'''<section class="wrap s season see"><div><h2>{head}</h2>
<p class="key"><i></i><b>1970s</b> {day(a0)} to {day(a1)}</p><p class="key now"><i></i><b>Now</b> {day(b0)} to {day(b1)}</p></div>
<svg viewBox="0 0 400 400" aria-hidden="true"><circle cx="200" cy="200" r="148"/><circle class="in" cx="200" cy="200" r="112"/>{arc(148, b0, bn, "n")}{arc(112, a0, an, "t")}{mon}{mark}</svg></section>'''

def rival(c):
    """who a city is first compared with: the biggest other city in its country, else the nearest one abroad"""
    home = [x for x in C if x["cc"] == c["cc"] and x is not c]
    return home[0] if home else min((x for x in C if x is not c and x["pop"] > 5e5), key=lambda x: (x["la"] - c["la"]) ** 2 + ((x["lo"] - c["lo"]) * math.cos(math.radians(c["la"]))) ** 2)
def facts(c): # what app.js needs to redraw the comparison: name, change, the shared counts, extra summer days
    return json.dumps([c["n"], round(c["d"], 2), c["same"], c["season"][1][2] - c["season"][0][2] if c.get("season") else None], ensure_ascii=False, separators=(",", ":"))
def duel(a, b):
    """the comparison table. app.js draws the same one (function duel); keep the two in step"""
    def row(label, x, y, sx, sy):
        m = max(abs(x), abs(y)) or 1
        side = lambda v, s, k: f'<span class="{k}{" win" if v == max(x, y) and x != y else ""}"><i style="--w:{max(0, v) / m:.3f}"></i><b>{s}</b></span>'
        return f'<div class="vr"><p>{label}</p>{side(x, sx, "l")}{side(y, sy, "r")}</div>'
    sg = lambda v, s: ("+" if v > 0 else "−" if v < 0 else "") + s
    d = [row("Warmer than in the 1970s", a["d"], b["d"], *[both(sg(round(x["d"], 1), deg(x["d"]) + "°"), sg(round(x["d"], 1), deg(x["d"], True) + "°")) for x in (a, b)])]
    def two(label, i):
        return "".join(row(label % t, a["same"][j][1], b["same"][j][1], a["same"][j][1], b["same"][j][1]).replace('class="vr"', 'class="vr %s"' % u) for j, t, u in ((i, "30\u00a0°C" if i == 0 else "20\u00a0°C", "c"), (i + 1, "85\u00a0°F" if i == 0 else "70\u00a0°F", "f")))
    d.append(two("Days above %s in a year now", 0)); s = [x["season"][1][2] - x["season"][0][2] if x.get("season") else None for x in (a, b)]
    d.append(row("Extra days of summer weather", s[0], s[1], sg(s[0], str(abs(s[0]))), sg(s[1], str(abs(s[1])))) if None not in s else two("Nights above %s in a year now", 2))
    return f'<div class="vh" style="--l:{max(len(a["n"]), len(b["n"]))}"><b>{e(a["n"])}</b><b>{e(b["n"])}</b></div>' + "".join(d)
def versus(c):
    r = rival(c)
    return f'''<section class="wrap s vs" data-vs="{r["s"]}"><div class="vtop"><h2>How does {e(c["n"])} compare?</h2>
<div class="find">{I["mag"]}<input type="text" role="combobox" aria-expanded="false" aria-controls="rivals" aria-autocomplete="list" aria-label="Compare with another city" placeholder="Compare with any city" autocomplete="off" autocapitalize="words" spellcheck="false" enterkeyhint="go"><ul class="list" id="rivals" role="listbox" aria-label="Cities" hidden></ul></div></div>
<div class="duel see" aria-live="polite">{duel(c, r)}</div></section>'''

def others(c):
    mine = [x for x in C if x["cc"] == c["cc"] and x is not c][:4]
    world = [BY[s] for s in ("delhi", "london", "new-york", "tokyo", "sao-paulo", "lagos", "paris", "sydney", "mexico-city") if s in BY and BY[s]["cc"] != c["cc"]]
    L = mine + world[:8 - len(mine)]; s = lambda x: ("+" if x["d"] >= .05 else "−" if x["d"] <= -.05 else "")
    return "".join(f'<li><a data-s="{x["s"]}" href="../../city/{x["s"]}/">{e(x["n"])} <span>{both(s(x) + deg(x["d"]) + "°", s(x) + deg(x["d"], True) + "°")}</span></a></li>' for x in L)

WARM = sum(c["d"] > 0 for c in C)
def city(c):
    say, cls, _ = verdict(c["d"]); n = e(c["n"])
    return f'''<div id="city" data-slug="{c["s"]}" data-x="{e(facts(c))}" data-share="{e("Is %s getting hotter? %s %s" % (c["n"], say, line(c, False)))}" data-share-f="{e("Is %s getting hotter? %s %s" % (c["n"], say, line(c, True)))}">
<section class="hero"><div class="wrap"><p class="where">{e(c["c"])}</p><h1 style="--l:{max(map(len, c["n"].replace("-", "- ").split()))}">Is {n} getting hotter?</h1>
<div class="say-row"><p class="ans"><b class="say {cls}">{say}</b> {line(c)}</p><button class="btn share" type="button">{I["share"]}Share</button></div></div>
{chart(c)}</section>
<section class="wrap s"><h2>A year in {n}, then and now</h2><p class="lead">The 1970s compared with {A}–{B}.</p><ul class="cards see">
{tiles(c)}</ul></section>
{wheel(c)}
{versus(c)}
<section class="wrap s"><h2>Three things to know</h2><ul class="cards">
<li class="know a"><strong>{WARM:,}</strong><h3>of {len(C):,} cities have warmed</h3><p>Since the 1970s, all over the world.</p><p class="src">Our count, from the same weather record</p></li>
<li class="know b"><strong>3 fuels</strong><h3>cause most of it</h3><p>Burning coal, oil and gas fills the air with gases that trap heat.</p><p class="src"><a href="https://www.un.org/en/climatechange/science/causes-effects-climate-change">United Nations</a></p></li>
<li class="know d"><strong>86%</strong><h3>of new power is renewable</h3><p>The fix is under way. Most of the power built in 2025 was solar.</p><p class="src"><a href="https://www.irena.org/News/pressreleases/2026/Apr/Near-700-GW-Surge-in-2025-Proves-Renewable-Energy-Resilience">International Renewable Energy Agency, 2026</a></p></li></ul></section>
<section class="wrap s help"><div><h2>What helps most</h2><p class="lead">Skipping one long flight cuts about as much as eight years of recycling.</p></div>
<ul>{"".join(f'<li><span>{a}<b>{b} t</b></span><i style="--w:{float(b) / 2.4:.3f}"></i></li>' for a, b in (("Living without a car", "2.4"), ("Skipping one long return flight", "1.6"), ("Eating plant-based", "0.8"), ("Recycling everything", "0.2")))}</ul>
<p class="note">Tonnes of CO₂ saved by one person in a year, on average in richer countries. The flight is a return trip across the Atlantic. <a href="https://doi.org/10.1088/1748-9326/aa7541">Wynes and Nicholas, 2017</a></p></section>
<section class="wrap s"><div class="more"><h2>Check another city</h2><ul class="chips">{others(c)}</ul></div></section>
</div>'''

def page(c, home=False):
    root = "" if home else "../../"; say = verdict(c["d"])[0]
    title = "Is your city getting hotter? | On Record" if home else "Is %s getting hotter? | On Record" % c["n"]
    desc = ("See how the weather in your city has changed since the 1970s. %s cities, one clear answer each." % f"{len(C):,}") if home else "%s %s See the record since %d." % (say, line(c, False), Y0)
    link = URL if home else URL + "city/%s/" % c["s"]; img = URL + ("og/home.png" if home else "og/%s.png" % c["s"])
    body = city(c)
    if home:
        body = body.replace('href="../../city/', 'href="city/')
        zones = "<script>ZONES=%s</script>" % json.dumps(zone_map(), separators=(",", ":"))
    return f'''<!doctype html>
<html lang="en" data-root="{root}"{' data-home' if home else ''}><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{link}">
<meta property="og:type" content="website"><meta property="og:site_name" content="On Record"><meta property="og:title" content="{e(title.split(" | ")[0])}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{link}"><meta property="og:image" content="{img}"><meta property="og:image:width" content="960"><meta property="og:image:height" content="504"><meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#A9D8FF"><link rel="icon" href="{root}site/icon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="{root}site/icon-180.png">
<link rel="preload" href="{root}site/figtree-latin.woff2" as="font" type="font/woff2" crossorigin><link rel="stylesheet" href="{root}site/{ver("app.css")}">
<script>(function(h){{var u;try{{u=localStorage.getItem("on.unit")}}catch(e){{}}h.dataset.unit=u||(/-(US|BS|BZ|KY|LR|PW|FM|MH)\\b/.test(navigator.language)?"f":"c"){';h.className="wait"' if home else ''}}})(document.documentElement)</script></head><body>
<header><div class="wrap top"><a class="logo" href="{root or "./"}">{MARK}On Record</a>
<div class="find" role="search">{I["mag"]}<input type="text" role="combobox" aria-expanded="false" aria-controls="cities" aria-autocomplete="list" aria-label="Search your city" placeholder="Search your city" autocomplete="off" autocapitalize="words" spellcheck="false" enterkeyhint="go"><button class="geo" type="button" aria-label="Use my location" title="Use my location">{I["geo"]}</button><ul class="list" id="cities" role="listbox" aria-label="Cities" hidden></ul></div>
<button class="unit" type="button" aria-label="Show Fahrenheit"><span class="uc">°C</span><span class="uf">°F</span></button></div></header>
<main>{body}</main>
<footer class="wrap"><details><summary>Where the numbers come from</summary><ul>
<li>Every temperature is from ERA5, the weather record kept by Europe’s Copernicus programme, read through <a href="https://open-meteo.com/">Open-Meteo</a>.</li>
<li>“Now” is the average of {A} to {B}. “1970s” is the average of 1970 to 1979.</li>
<li>ERA5 covers the world in squares about 28 km wide, so a number can differ from the weather station near you.</li>
<li>Summer weather, or the hot season, means days as warm as the warmest three months of a 1970s year.</li>
<li>A night above 20 °C never drops below it. A muggy day has an average dew point of 21 °C or more (24 °C in the most humid cities). A frosty night drops to 0 °C or below.</li>
<li>Records before 1979, when weather satellites began, are less certain.</li>
<li>City names are from <a href="https://www.geonames.org/">GeoNames</a> (CC BY 4.0). The code and data are <a href="https://github.com/agoshbaranwal/on-record">on GitHub</a>.</li></ul></details></footer>
<div class="toast" role="status" aria-live="polite"></div>{zones if home else ""}<script src="{root}site/{ver("app.js")}" defer></script></body></html>
'''
def zone_map():
    """time zone -> the biggest city we hold in it; old zone names as "@old": "new" (browsers still use some)"""
    z = {}
    for c in C: z.setdefault(c["tz"], c["s"])            # C is sorted by population
    p = pathlib.Path("/usr/share/zoneinfo/tzdata.zi")
    if not p.exists(): import tzdata; p = pathlib.Path(tzdata.__file__).parent / "zoneinfo" / "tzdata.zi"
    for l in p.read_text().splitlines():
        if l.startswith("L "):
            _, new, old = l.split()[:3]
            if new in z and old not in z: z["@" + old] = new
            elif old in z and new not in z: z["@" + new] = old
    return z

if __name__ == "__main__":
    few = "--few" in sys.argv
    todo = [c for c in C if not few or c["s"] in ("mumbai", "lucknow", "london", "new-york", "delhi", "madrid", "jakarta", "moscow", "lagos", "thiruvananthapuram")]
    if not few: shutil.rmtree(ROOT / "city", ignore_errors=True)
    for c in todo:
        d = ROOT / "city" / c["s"]; d.mkdir(parents=True, exist_ok=True); (d / "index.html").write_text(page(c))
    (ROOT / "index.html").write_text(page(BY["london"], home=True))
    (ROOT / "data" / "cities.json").write_text(json.dumps([[c["s"], c["n"], c["c"], c["la"], c["lo"], c["d"]] + ([(c["a"] + " " + c["o"]).strip()] if c["a"] != c["n"] or c["o"] else []) for c in C], ensure_ascii=False, separators=(",", ":")))
    if not few:
        (ROOT / "404.html").write_text(page(BY["london"], home=True).replace('data-root=""', 'data-root="/on-record/"').replace('href="site/', 'href="/on-record/site/').replace('src="site/', 'src="/on-record/site/').replace('href="./"', 'href="/on-record/"').replace('href="city/', 'href="/on-record/city/'))
        (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join("<url><loc>%s</loc></url>" % u for u in [URL] + [URL + "city/%s/" % c["s"] for c in C]) + "</urlset>\n")
        (ROOT / "robots.txt").write_text("User-agent: *\nAllow: /\nSitemap: %ssitemap.xml\n" % URL)
    print(len(todo), "city pages;", WARM, "of", len(C), "warmer; page", len(page(todo[0])) // 1024, "KB")
