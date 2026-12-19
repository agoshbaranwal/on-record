/* On Record. Every page is complete HTML; this only adds search, units, the chart read-out and sharing. */
(function () {
  var D = document, H = D.documentElement, ROOT = new URL(H.getAttribute("data-root") || ".", location.href).href, $ = function (s, n) { return (n || D).querySelector(s); };
  function store(k, v) { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) { return null; } }
  function isF() { return H.getAttribute("data-unit") === "f"; }

  /* ---- bars and the season wheel fill in as they arrive on screen ---- */
  var io = window.IntersectionObserver && !matchMedia("(prefers-reduced-motion:reduce)").matches ? new IntersectionObserver(function (es) {
    es.forEach(function (x) { if (x.isIntersecting) { io.unobserve(x.target); x.target.classList.remove("hold"); } });
  }, { threshold: .25 }) : null;
  function watch() { if (io) D.querySelectorAll(".see").forEach(function (n) { if (n.getBoundingClientRect().top > innerHeight * .9) { n.classList.add("hold"); io.observe(n); } }); }

  /* ---- show a city: fetch its page, swap the part that belongs to it ---- */
  function swap(html, slug, push) {
    var doc = new DOMParser().parseFromString(html, "text/html"), fresh = doc.getElementById("city"), old = $("#city");
    if (!fresh || !old) return false;
    fresh.querySelectorAll("a[data-s]").forEach(function (a) { a.href = ROOT + "city/" + a.getAttribute("data-s") + "/"; });
    old.replaceWith(D.adoptNode(fresh)); watch(); D.title = doc.title; store("on.city", slug);
    if (push) { history.pushState({ s: slug }, "", ROOT + "city/" + slug + "/"); scrollTo(0, 0); say(doc.title); }
    return true;
  }
  function open(slug, push) {
    return fetch(ROOT + "city/" + slug + "/").then(function (r) { if (!r.ok) throw 0; return r.text(); })
      .then(function (t) { if (!swap(t, slug, push)) throw 0; });
  }
  function go(slug) { close(); open(slug, true).catch(function () { location.href = ROOT + "city/" + slug + "/"; }); }
  addEventListener("popstate", function (e) { if (e.state && e.state.s) open(e.state.s, false).catch(function () { location.reload(); }); else location.reload(); });

  /* ---- search ---- */
  var box = $(".find input"), list = $(".list"), all = null, pick = -1, loading = null;
  function cities() {
    return loading || (loading = fetch(ROOT + "data/cities.json").then(function (r) { return r.json(); }).then(function (j) { return all = j; }).catch(function () { loading = null; return []; }));
  }
  function plain(s) { return s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9 ]+/g, " ").trim(); }
  function esc(s) { return s.replace(/[&<>"]/g, function (c) { return "&#" + c.charCodeAt(0) + ";"; }); }
  function match(q) {
    q = plain(q); if (!q) return all.slice(0, 7);
    var a = [], b = [], c = [];
    all.forEach(function (x) {
      var n = x._ || (x._ = plain(x[1]) + "|" + plain(x[6] || "") + "|" + plain(x[2])), i = n.indexOf(q);
      if (i < 0) return; if (i === 0) a.push(x); else if (/[ |]/.test(n.charAt(i - 1))) b.push(x); else c.push(x);
    });
    return a.concat(b, c).slice(0, 8);
  }
  function show(rows, note) {
    pick = -1;
    list.innerHTML = rows.map(function (x, i) {
      return '<li role="option" id="o' + i + '" aria-selected="false"><a tabindex="-1" href="' + ROOT + "city/" + x[0] + '/" data-s="' + x[0] + '">' + esc(x[1]) + "<small>" + esc(x[2]) + "</small></a></li>";
    }).join("") + (note ? "<li role=\"presentation\"><p>" + note + "</p></li>" : "");
    list.hidden = false; box.setAttribute("aria-expanded", "true");
  }
  function close() { list.hidden = true; box.setAttribute("aria-expanded", "false"); box.removeAttribute("aria-activedescendant"); box.blur(); box.value = ""; }
  function refresh() {
    cities().then(function () {
      if (D.activeElement !== box) return;
      if (!all) return show([], "Search isn’t loading. Check your connection.");
      var m = match(box.value);
      if (m.length) show(m); else {
        show([], "Looking further…"); far(box.value);
      }
    });
  }
  /* a smaller place: find it on the map, offer the nearest city we hold */
  var ft = 0;
  function far(q) {
    clearTimeout(ft); ft = setTimeout(function () {
      fetch("https://geocoding-api.open-meteo.com/v1/search?count=3&language=en&format=json&name=" + encodeURIComponent(q)).then(function (r) { return r.json(); }).then(function (j) {
        if (box.value !== q) return;
        var p = (j.results || [])[0]; if (!p) return show([], "No place called “" + esc(q) + "”. Try the nearest big city.");
        var n = near(p.latitude, p.longitude).filter(function (x) { return x.km < 300; }).slice(0, 2);
        if (!n.length) return show([], "We don’t have a city near " + esc(p.name) + " yet.");
        show(n.map(function (x) { return [x.c[0], x.c[1], x.km + " km from " + p.name]; }));
      }).catch(function () { if (box.value === q) show([], "No match. Try the nearest big city."); });
    }, 350);
  }
  function near(la, lo) {
    var p = Math.PI / 180;
    return all.map(function (c) {
      var h = Math.pow(Math.sin((c[3] - la) * p / 2), 2) + Math.cos(la * p) * Math.cos(c[3] * p) * Math.pow(Math.sin((c[4] - lo) * p / 2), 2);
      return { c: c, km: Math.round(12742 * Math.asin(Math.sqrt(h))) };
    }).sort(function (a, b) { return a.km - b.km; });
  }
  box.addEventListener("focus", refresh); box.addEventListener("input", refresh);
  box.addEventListener("keydown", function (e) {
    var li = list.querySelectorAll("[role=option]");
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault(); if (!li.length) return;
      pick = (pick + (e.key === "ArrowDown" ? 1 : -1) + li.length) % li.length;
      li.forEach(function (x, i) { x.setAttribute("aria-selected", String(i === pick)); });
      box.setAttribute("aria-activedescendant", "o" + pick); li[pick].scrollIntoView({ block: "nearest" });
    } else if (e.key === "Enter") { e.preventDefault(); var a = li[Math.max(0, pick)]; if (a) go($("a", a).getAttribute("data-s")); }
    else if (e.key === "Escape") close();
  });
  D.addEventListener("pointerdown", function (e) { if (!list.hidden && !e.target.closest(".find")) { list.hidden = true; box.setAttribute("aria-expanded", "false"); } });
  $(".geo").addEventListener("click", function () {
    var b = this; if (!navigator.geolocation) return say("This browser can’t share a location.");
    b.setAttribute("aria-busy", "true");
    navigator.geolocation.getCurrentPosition(function (p) {
      cities().then(function () { b.removeAttribute("aria-busy"); var n = all && near(p.coords.latitude, p.coords.longitude)[0]; if (n) go(n.c[0]); });
    }, function () { b.removeAttribute("aria-busy"); say("No location. Search for your city instead."); box.focus(); }, { timeout: 9000, maximumAge: 6e5 });
  });

  /* ---- clicks: city links, units, share ---- */
  D.addEventListener("click", function (e) {
    var a = e.target.closest("[data-s]");
    if (a && !e.metaKey && !e.ctrlKey && !e.shiftKey) { e.preventDefault(); return go(a.getAttribute("data-s")); }
    if (e.target.closest(".unit")) { var u = isF() ? "c" : "f"; H.setAttribute("data-unit", u); store("on.unit", u); label(); }
    if (e.target.closest(".share")) share();
  });
  function label() { $(".unit").setAttribute("aria-label", isF() ? "Show Celsius" : "Show Fahrenheit"); }
  function share() {
    var c = $("#city"), t = c.getAttribute(isF() ? "data-share-f" : "data-share"), u = ROOT + "city/" + c.getAttribute("data-slug") + "/";
    if (navigator.share && matchMedia("(pointer:coarse)").matches) return navigator.share({ title: D.title, text: t, url: u }).catch(function () {});
    (navigator.clipboard ? navigator.clipboard.writeText(t + " " + u) : Promise.reject()).then(function () { say("Link copied"); }, function () { prompt("Copy this link", u); });
  }
  var tt = 0;
  function say(s) { var t = $(".toast"); t.textContent = s; t.classList.add("on"); clearTimeout(tt); tt = setTimeout(function () { t.classList.remove("on"); }, 2200); }

  /* ---- chart read-out: touch, mouse or arrow keys ---- */
  function read(plot, i) {
    var v = JSON.parse(plot.getAttribute("data-v")), n = v.length, y0 = +plot.getAttribute("data-y0"), cur = $(".cur", plot), tip = $(".tip", plot);
    i = Math.max(0, Math.min(n - 1, i)); plot._i = i;
    var x = v[i] * (isF() ? 1.8 : 1), s = Math.abs(x).toFixed(1);
    cur.hidden = tip.hidden = false; cur.style.left = i / n * 100 + "%"; cur.style.width = 100 / n + "%";
    tip.innerHTML = (y0 + i) + " <span>" + (s === "0.0" ? "same as the 1970s" : s + "° " + (x > 0 ? "warmer" : "cooler")) + "</span>";
    var w = plot.clientWidth, half = tip.offsetWidth / 2; tip.style.left = Math.max(half, Math.min(w - half, (i + .5) / n * w)) + "px";
  }
  function at(e) { var p = e.target.closest && e.target.closest(".plot"); if (!p) return; var r = p.getBoundingClientRect(); read(p, Math.floor((e.clientX - r.left) / r.width * JSON.parse(p.getAttribute("data-v")).length)); }
  D.addEventListener("pointermove", at); D.addEventListener("pointerdown", at);
  function off(p) { if (p) { $(".cur", p).hidden = $(".tip", p).hidden = true; } }
  D.addEventListener("pointerover", function (e) { if (!(e.target.closest && e.target.closest(".plot"))) off($(".plot")); });
  D.addEventListener("focusout", function (e) { if (e.target.classList && e.target.classList.contains("plot")) off(e.target); });
  D.addEventListener("keydown", function (e) {
    var p = e.target.classList && e.target.classList.contains("plot") ? e.target : null; if (!p) return;
    var n = JSON.parse(p.getAttribute("data-v")).length, i = p._i == null ? n : p._i;
    if (e.key === "ArrowLeft") read(p, i - 1); else if (e.key === "ArrowRight") read(p, Math.min(n - 1, i + 1)); else return; e.preventDefault();
  });

  /* ---- home page: open on your last city, else the biggest one in your time zone ---- */
  label(); watch();
  if (H.hasAttribute("data-home")) {
    var s = store("on.city"), z = ""; try { z = Intl.DateTimeFormat().resolvedOptions().timeZone; } catch (e) {}
    s = s || (window.ZONES && (ZONES[z] || ZONES[ZONES["@" + z]]));
    var done = function () { H.classList.remove("wait"); };
    if (s) { history.replaceState({ s: s }, ""); open(s, false).then(done, done); setTimeout(done, 1500); } else done();
  } else { var cs = $("#city").getAttribute("data-slug"); store("on.city", cs); history.replaceState({ s: cs }, ""); }
  if ("serviceWorker" in navigator) navigator.serviceWorker.getRegistrations().then(function (r) { r.forEach(function (x) { x.unregister(); }); });
})();
