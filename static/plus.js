"use strict";
/* EventSync PLUS - 50 features (10 each: Register, My pass, Sessions, Check-in, Organizer), 3D in every section.
   One file, no downloads. Loaded by base.html after the other scripts. */
(function () {
  var D = document, P = location.pathname;
  var $ = function (s, r) { return (r || D).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || D).querySelectorAll(s)); };
  var LS = {
    g: function (k, d) { try { var v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } },
    s: function (k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
  };
  function h(tag, at, html) {
    var e = D.createElement(tag);
    for (var k in (at || {})) e.setAttribute(k, at[k]);
    if (html != null) e.innerHTML = html;
    return e;
  }
  function btn(txt, fn, cls) { var b = h("button", { type: "button", "class": cls || "ghost" }, txt); b.onclick = fn; return b; }
  function chips(list, fn) {
    var w = h("div", { "class": "chips" });
    list.forEach(function (t) { w.appendChild(btn(t, function () { fn(t, w); }, "chip")); });
    return w;
  }
  var AC;
  function beep(f, ms) {
    try {
      AC = AC || new (window.AudioContext || window.webkitAudioContext)();
      var o = AC.createOscillator(), g = AC.createGain();
      o.frequency.value = f; g.gain.value = .12; o.connect(g); g.connect(AC.destination);
      o.start(); o.stop(AC.currentTime + ms / 1000);
    } catch (e) {}
  }
  function copy(txt, note) {
    var done = function () { toast(note || "Copied"); };
    if (navigator.clipboard) navigator.clipboard.writeText(txt).then(done, done);
    else { var t = h("textarea"); t.value = txt; D.body.appendChild(t); t.select(); try { D.execCommand("copy"); } catch (e) {} t.remove(); done(); }
  }
  function toast(m) {
    var t = h("div", { "class": "toast" }, m); D.body.appendChild(t);
    setTimeout(function () { t.remove(); }, 1800);
  }

  var css = ".chips{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0}.chip{font:inherit;font-size:13px;padding:5px 12px;border-radius:20px;border:1px solid var(--line);background:var(--card);color:var(--ink);cursor:pointer}" +
    ".chip.on{background:linear-gradient(135deg,var(--a),var(--b));color:#fff;border-color:transparent}.p3d{display:block;margin:8px auto;max-width:100%;cursor:grab;border-radius:14px;background:radial-gradient(circle at 50% 30%,#232d63,#0a0e22)}" +
    ".toast{position:fixed;bottom:24px;left:50%;transform:translateX(-50%);background:#172046;color:#fff;padding:10px 18px;border-radius:20px;z-index:99}" +
    ".meter{height:8px;border-radius:6px;background:var(--line);overflow:hidden}.meter i{display:block;height:100%;width:0;background:linear-gradient(90deg,#f43,#fb0,#2c6);transition:width .3s}" +
    ".rules{list-style:none;padding:0;margin:0;font-size:13px}.rules li.ok{color:#10802f}.rules li:before{content:'\\25CB  '}.rules li.ok:before{content:'\\2714  '}" +
    ".warnline{color:#b36b00;font-size:13px}.sw{display:inline-block;width:26px;height:26px;border-radius:50%;border:2px solid #fff;box-shadow:0 0 0 1px var(--line);cursor:pointer;margin-right:6px}" +
    ".blur{filter:blur(12px)}.bright{background:#fff!important;color:#000!important}.star{position:absolute;right:12px;top:10px;font-size:22px;background:none;border:0;cursor:pointer;color:#c90}" +
    ".cards.list{grid-template-columns:1fr}.card{position:relative}.dot{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px}" +
    ".flashfull{position:fixed;inset:0;z-index:90;opacity:.55;pointer-events:none}.offline{background:#d61f45;color:#fff;text-align:center;padding:6px}" +
    ".hist{max-height:220px;overflow:auto;font-size:13px;padding:0;list-style:none}.hist li{padding:4px 0;border-bottom:1px solid var(--line)}.stats{display:flex;gap:10px;flex-wrap:wrap}.stats span{margin-right:8px;padding:4px 12px;border-radius:14px;background:var(--line)}";
  D.head.appendChild(h("style", {}, css));

  /* ---------- tiny 3D helpers (use the existing T3 engine) ---------- */
  function needT3(cb) {
    if (window.T3) return cb();
    var a = $('script[src*="app.js"]'), s = h("script", { src: a ? a.src.replace("app.js", "three.js") : "/static/three.js" });
    s.onload = cb; D.head.appendChild(s);
  }
  function scene(parent, w, ht, draw, before, fixed) {
    var c = h("canvas", { width: w, height: ht, "aria-label": "3D view" }); c.className = "p3d";
    if (before) parent.insertBefore(c, before); else parent.appendChild(c);
    var ctx = c.getContext("2d"), S = { c: c, cam: { yaw: .6, pitch: .55, zoom: 1, cy: .72 } }, drag = null, auto = true;
    c.onmousedown = function (e) { drag = e.clientX; auto = false; };
    addEventListener("mouseup", function () { drag = null; auto = true; });
    c.onmousemove = function (e) { if (drag != null) { S.cam.yaw += (e.clientX - drag) * .01; drag = e.clientX; } };
    c.onwheel = function (e) { e.preventDefault(); S.cam.zoom = Math.max(.5, Math.min(2.5, S.cam.zoom - e.deltaY * .001)); };
    (function f(t) {
      var faces = [], post = draw(faces, t / 1000, S);
      ctx.clearRect(0, 0, w, ht); if (auto && !fixed) S.cam.yaw += .008;
      T3.draw(ctx, faces, S.cam); if (post) post(ctx);
      requestAnimationFrame(f);
    })(0);
    return S;
  }
  function poly(f, p, rgb, s, a) { f.push({ p: p, rgb: rgb, s: s, a: a }); }
  function slab(f, c, w, hh, d, ang, rgb, a) {
    var co = Math.cos(ang), si = Math.sin(ang), v = [], i;
    for (i = 0; i < 8; i++) { var x = i & 1 ? w : -w, y = i & 2 ? hh : -hh, z = i & 4 ? d : -d; v.push([c[0] + x * co - z * si, c[1] + y, c[2] + x * si + z * co]); }
    [[0, 1, 3, 2, .8], [4, 6, 7, 5, .7], [0, 2, 6, 4, .6], [1, 5, 7, 3, .9], [2, 3, 7, 6, 1.15], [0, 4, 5, 1, .5]].forEach(function (q) { poly(f, [v[q[0]], v[q[1]], v[q[2]], v[q[3]]], rgb, q[4], a); });
  }
  function cyl(f, cx, cz, y0, hh, r, rgb, a) {
    var n = 14, b = [], t = [], i, j;
    for (i = 0; i < n; i++) { var q = i / n * 6.2832, x = cx + Math.cos(q) * r, z = cz + Math.sin(q) * r; b.push([x, y0, z]); t.push([x, y0 + hh, z]); }
    for (i = 0; i < n; i++) { j = (i + 1) % n; poly(f, [b[i], b[j], t[j], t[i]], rgb, .75 + .4 * Math.cos(i / n * 6.2832), a); }
    poly(f, t, rgb, 1.15, a);
  }
  function dot(c, S, w, ht, p, r, col) {
    var q = T3.project(p, S.cam, w, ht), k = 900 / (900 + q[2]);
    c.beginPath(); c.arc(q[0], q[1], Math.max(1.5, r * k), 0, 6.2832); c.fillStyle = col; c.fill();
  }
  function tanks(parent, items, before) {   /* glass tanks: capacity / registered / checked-in */
    return scene(parent, 720, 300, function (f) {
      var n = items.length || 1, mx = Math.max.apply(null, items.map(function (i) { return i.a; }).concat(1)), gap = Math.min(80, 560 / n);
      items.forEach(function (it, i) {
        var x = (i - (n - 1) / 2) * gap, H = it.a / mx * 150 + 20, A = it.a || 1;
        cyl(f, x, 0, -70, H, 24, [120, 140, 255], .2);
        cyl(f, x, 0, -70, H * Math.min(1, it.r / A), 19, [60, 150, 255], .9);
        cyl(f, x, 0, -70, H * Math.min(1, it.b / A), 10, [60, 220, 130], 1);
      });
    }, before);
  }

  /* =============== 1. REGISTER (10 features) =============== */
  function register() {
    var f = $("form.stack"); if (!f || !f.elements.password) return;
    var n = f.elements.display_name, s = f.elements.student_id, p = f.elements.password, col = [110, 80, 255], score = 0;
    var pl = p.parentNode;
    pl.appendChild(btn("Show password", function (e) { p.type = p.type === "password" ? "text" : "password"; e.target.textContent = p.type === "password" ? "Show password" : "Hide password"; })); // 1 show/hide
    var cap = h("div", { "class": "warnline hide" }, "Caps Lock is ON"); pl.appendChild(cap);                                                     // 4 caps warning
    p.addEventListener("keyup", function (e) { cap.classList.toggle("hide", !(e.getModifierState && e.getModifierState("CapsLock"))); });
    var meter = h("div", { "class": "meter" }, "<i></i>"), rules = h("ul", { "class": "rules" }, "<li>8 or more characters</li><li>a letter</li><li>a number</li><li>12+ characters = extra strong</li>");
    pl.appendChild(meter); pl.appendChild(rules);                                                                                                // 2 strength meter, 3 rule checklist
    pl.appendChild(btn("Make a strong password", function () {                                                                                   // 5 generator
      var a = "abcdefghijkmnopqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789!@#$%", x = new Uint32Array(14); crypto.getRandomValues(x);
      p.value = Array.prototype.map.call(x, function (v) { return a[v % a.length]; }).join("") + "a1"; p.type = "text"; upd();
    }));
    n.addEventListener("blur", function () { n.value = n.value.replace(/\s+/g, " ").trim().replace(/\b[a-z]/g, function (c) { return c.toUpperCase(); }); upd(); }); // 6 tidy name
    var cnt = h("small", { "class": "muted" }); s.parentNode.appendChild(cnt);                                                                   // 7 ID cleaner + counter
    s.addEventListener("input", function () { s.value = s.value.replace(/[^A-Za-z0-9_-]/g, ""); cnt.textContent = s.value.length + " / 20 (letters, numbers, - _)"; upd(); });
    var prog = h("div", { "class": "meter" }, "<i></i>"); f.insertBefore(prog, f.firstChild);                                                    // 10 form progress + saved draft
    var d = LS.g("reg_draft", {}); if (!n.value && d.n) n.value = d.n; if (!s.value && d.s) s.value = d.s;
    var sw = h("div", {}, "Badge colour: ");                                                                                                     // 9 colour picker
    [[110, 80, 255], [30, 170, 110], [240, 120, 40], [220, 50, 110], [30, 150, 220]].forEach(function (c) {
      var b = h("span", { "class": "sw" }); b.style.background = "rgb(" + c + ")"; b.onclick = function () { col = c; }; sw.appendChild(b);
    });
    f.insertBefore(sw, f.firstChild);
    function upd() {
      var v = p.value, ok = [v.length >= 8, /[A-Za-z]/.test(v), /\d/.test(v), v.length >= 12];
      $$("li", rules).forEach(function (li, i) { li.className = ok[i] ? "ok" : ""; });
      score = ok.filter(Boolean).length; $("i", meter).style.width = score * 25 + "%";
      var done = (n.value.trim().length > 1) + (s.value.length > 2) + (ok[0] && ok[1] && ok[2]);
      $("i", prog).style.width = Math.round(done / 3 * 100) + "%";
      LS.s("reg_draft", { n: n.value, s: s.value });
    }
    [n, s, p].forEach(function (e) { e.addEventListener("input", upd); }); upd();
    needT3(function () {                                                                                                                         // 8 live 3D spinning badge + orbit of strength dots
      var box = h("div"); f.parentNode.insertBefore(box, f);
      var S = scene(box, 460, 260, function (fc, t, S) {
        slab(fc, [0, 0, 0], 60, 82, 4, t * 1.1, col, .95);
        return function (c) {
          var lit = Math.round(score * 14 / 4);
          for (var i = 0; i < 14; i++) { var a = t * .8 + i * 6.2832 / 14; dot(c, S, 460, 260, [125 * Math.cos(a), 30 * Math.sin(a * 2), 125 * Math.sin(a)], 7, i < lit ? "#3ddc84" : "rgba(160,160,190,.45)"); }
          c.fillStyle = "#fff"; c.textAlign = "center"; c.font = "bold 15px Segoe UI"; c.fillText(n.value || "Your name", 230, 238); c.font = "12px Segoe UI"; c.fillText(s.value || "STUDENT ID", 230, 255);
        };
      }, null, true);
      S.cam.yaw = .3; S.cam.pitch = .3; S.cam.cy = .45;
    });
  }

  /* =============== 2. MY PASS (10 features) =============== */
  function passPage() {
    var pass = $("#pass"); if (!pass) return;
    var tok = $("#token"), qr = $("#qr"), msg = $("#msg"), cnt = $("#count"), left = 0, row = h("div", { "class": "row" });
    pass.insertBefore(row, tok.nextSibling);
    row.appendChild(btn("Copy code", function () { copy(tok.textContent.replace("-", ""), "Code copied"); }));                  // 1 copy
    row.appendChild(btn("Hide / show", function () { tok.classList.toggle("blur"); qr.classList.toggle("blur"); }));              // 2 privacy blur
    row.appendChild(btn("Full screen", function () { (pass.requestFullscreen || pass.webkitRequestFullscreen).call(pass); }));    // 3 fullscreen
    row.appendChild(btn("Bright mode", function () { pass.classList.toggle("bright"); }));                                       // 4 brightness
    row.appendChild(btn("Save as image", function () {                                                                            // 5 PNG
      var c = h("canvas", { width: 600, height: 760 }), x = c.getContext("2d");
      x.fillStyle = "#fff"; x.fillRect(0, 0, 600, 760); x.fillStyle = "#172046"; x.textAlign = "center";
      x.font = "bold 30px Segoe UI"; x.fillText($("h1", pass).textContent, 300, 60);
      try { x.drawImage(qr, 100, 100, 400, 400); } catch (e) {}
      x.font = "bold 56px Consolas"; x.fillText(tok.textContent, 300, 590); x.font = "18px Segoe UI"; x.fillText("EventSync pass - code changes every 45 s", 300, 650);
      var a = h("a", { download: "my-pass.png", href: c.toDataURL("image/png") }); a.click();
    }));
    row.appendChild(btn("Share", function () {                                                                                    // 6 share
      var t = $("h1", pass).textContent + " - " + $("p", pass).textContent;
      if (navigator.share) navigator.share({ title: "EventSync", text: t }).catch(function () {}); else copy(t, "Details copied");
    }));
    var off = h("div", { "class": "offline hide" }, "You are offline - the code will refresh when the network returns"); D.body.insertBefore(off, D.body.firstChild); // 7 offline banner
    function net() { off.classList.toggle("hide", navigator.onLine); } addEventListener("online", net); addEventListener("offline", net); net();
    var done = false;                                                                                                             // 8 checked-in sound + vibrate
    new MutationObserver(function () {
      if (!done && /checked in/i.test(msg.textContent)) { done = true; beep(880, 200); setTimeout(function () { beep(1175, 300); }, 220); if (navigator.vibrate) navigator.vibrate([200, 100, 200]); }
    }).observe(msg, { childList: true });
    try { if (navigator.wakeLock) navigator.wakeLock.request("screen").catch(function () {}); } catch (e) {}                      // 9 keep screen on
    needT3(function () {                                                                                                          // 10 3D flipping ticket + countdown ring
      var S = scene(pass, 460, 260, function (fc, t, S) {
        var m = /(\d+)/.exec(cnt.textContent); left = m ? +m[1] : 0;
        slab(fc, [0, 0, 0], 55, 75, 3, Math.sin(t * 1.2) * 1.1, [110, 80, 255], .95);
        return function (c) {
          var lit = Math.round(left / 45 * 40);
          for (var i = 0; i < 40; i++) { var a = i / 40 * 6.2832 - 1.5708; dot(c, S, 460, 260, [115 * Math.cos(a), -115 * Math.sin(a), 0], 5, i < lit ? (left < 10 ? "#ff5a3c" : "#3ddc84") : "rgba(160,160,190,.3)"); }
          c.fillStyle = "#fff"; c.textAlign = "center"; c.font = "bold 18px Segoe UI"; c.fillText(left + " s", 230, 132);
        };
      }, row, true);
      S.cam.yaw = .25; S.cam.pitch = .1; S.cam.cy = .5;
    });
  }
  function passList() {
    var cards = $$(".cards .card"); if (!cards.length || $("#pass")) return;
    var box = $(".cards"), st = function (c) { return ($("b", c) || {}).textContent || ""; };
    box.parentNode.insertBefore(chips(["all", "registered", "checked in", "waitlisted"], function (t, w) {
      $$(".chip", w).forEach(function (b) { b.classList.toggle("on", b.textContent === t); });
      cards.forEach(function (c) { c.classList.toggle("hide", t !== "all" && st(c) !== t); });
    }), box);
    needT3(function () {
      scene(box.parentNode, 460, 220, function (fc) {
        var m = (cards.length - 1) / 2;
        cards.forEach(function (c, i) {
          var ok = st(c) === "checked in";
          slab(fc, [(i - m) * 42, 0, -Math.abs(i - m) * 12], 20, 55, 3, (i - m) * .28, ok ? [60, 200, 130] : [110, 80, 255], .95);
        });
      }, box);
    });
  }

  /* =============== 3. SESSIONS (10 features) =============== */
  function sessions() {
    var box = $(".cards"), cards = $$(".cards .card");
    if (!box || !cards.length || P.replace(/\/$/, "") !== "/sessions") return;
    var info = cards.map(function (c, i) {
      var pr = $("progress", c) || { max: 1, value: 0 };
      return { c: c, i: i, t: $("h3", c).textContent, max: +pr.max, v: +pr.value, mine: !!$("b", c), href: c.getAttribute("href") };
    });
    var favs = LS.g("fav", []), mode = "all", q = "", sort = "time";
    var bar = h("div", { "class": "row" }), si = h("input", { placeholder: "Instant search  ( / )" }), so = h("select", {}, "<option value='time'>Sort: time</option><option value='seats'>Sort: seats left</option><option value='title'>Sort: A to Z</option>");
    var cntEl = h("span", { "class": "muted" }); bar.appendChild(si); bar.appendChild(so); bar.appendChild(cntEl);                    // 3 instant search, 1 sort, 7 counter
    bar.appendChild(btn("Grid / list", function () { box.classList.toggle("list"); }));                                                      // 6 view toggle
    var ch = chips(["all", "open", "full", "mine", "\u2605 favourites"], function (t, w) { mode = t; apply(); });                           // 2 chips
    box.parentNode.insertBefore(bar, box); box.parentNode.insertBefore(ch, box);
    info.forEach(function (o) {
      var pct = o.max ? o.v / o.max : 0, d = h("span", { "class": "dot" }); d.style.background = pct >= 1 ? "#d61f45" : pct > .7 ? "#f0a000" : "#2c6";   // 5 colour dot
      $("h3", o.c).insertBefore(d, $("h3", o.c).firstChild);
      var s = h("button", { type: "button", "class": "star", title: "Favourite" }, favs.indexOf(o.href) > -1 ? "\u2605" : "\u2606");     // 4 favourites
      s.onclick = function (e) { e.preventDefault(); e.stopPropagation(); var k = favs.indexOf(o.href); if (k > -1) favs.splice(k, 1); else favs.push(o.href); LS.s("fav", favs); s.textContent = k > -1 ? "\u2606" : "\u2605"; apply(); };
      o.c.appendChild(s);
    });
    function apply() {
      var shown = info.filter(function (o) {
        var m = !q || o.t.toLowerCase().indexOf(q) > -1;
        if (mode === "open") m = m && o.v < o.max; if (mode === "full") m = m && o.v >= o.max;
        if (mode === "mine") m = m && o.mine; if (mode[0] === "\u2605") m = m && favs.indexOf(o.href) > -1;
        return m;
      });
      shown.sort(function (a, b) { return sort === "seats" ? (b.max - b.v) - (a.max - a.v) : sort === "title" ? a.t.localeCompare(b.t) : a.i - b.i; });
      info.forEach(function (o) { o.c.classList.add("hide"); }); shown.forEach(function (o) { o.c.classList.remove("hide"); box.appendChild(o.c); });
      cntEl.textContent = shown.length + " of " + info.length + " sessions";
      $$(".chip", ch).forEach(function (b) { b.classList.toggle("on", b.textContent === mode); });
    }
    si.oninput = function () { q = si.value.toLowerCase(); apply(); }; so.onchange = function () { sort = so.value; apply(); };
    D.addEventListener("keydown", function (e) { if (e.key === "/" && D.activeElement.tagName !== "INPUT") { e.preventDefault(); si.focus(); } });       // 7 shortcut
    apply();
    needT3(function () {                                                                                                                    // 8 3D carousel of sessions
      var n = info.length, R = Math.min(150, 50 + n * 16);
      var S = scene(box.parentNode, 720, 300, function (f, t, S) {
        var lab = [];
        info.forEach(function (o, i) {
          var a = i / n * 6.2832, x = Math.cos(a) * R, z = Math.sin(a) * R, pc = o.max ? o.v / o.max : 0, H = 25 + pc * 70;
          slab(f, [x, -60 + H / 2, z], 14, H / 2, 14, -a, pc >= 1 ? [220, 60, 90] : pc > .7 ? [240, 170, 40] : [60, 200, 130], .95);
          lab.push({ p: [x, -60 + H + 10, z], t: o.t });
        });
        cyl(f, 0, 0, -64, 4, R + 40, [110, 80, 255], .35);
        return function (c) { c.fillStyle = "#fff"; c.font = "11px Segoe UI"; c.textAlign = "center"; lab.forEach(function (l) { var q = T3.project(l.p, S.cam, 720, 300); c.fillText(l.t.slice(0, 12), q[0], q[1]); }); };
      }, bar);
      S.cam.cy = .62;
    });
  }
  function sessionDetail() {
    var pn = $("section.panel.narrow"), pr = $("progress"); if (!pn || !pr || !/^\/sessions\/./.test(P)) return;
    var max = +pr.max, v = +pr.value, row = h("div", { "class": "row" });
    row.appendChild(btn("Copy link", function () { copy(location.href, "Link copied"); }));                                                // 9 copy link
    row.appendChild(btn("Share", function () { if (navigator.share) navigator.share({ title: $("h1", pn).textContent, url: location.href }).catch(function () {}); else copy(location.href, "Link copied"); })); // 10 share
    pn.appendChild(row);
    needT3(function () {                                                                                                                    // 3D seat sphere (blue = taken)
      var n = Math.min(max, 120);
      var S = scene(pn, 440, 260, function (fc, t, S) {
        return function (c) {
          var pts = [], i;
          for (i = 0; i < n; i++) { var ph = Math.acos(1 - 2 * (i + .5) / n), th = 2.39996 * i; pts.push({ p: [100 * Math.sin(ph) * Math.cos(th), 100 * Math.cos(ph), 100 * Math.sin(ph) * Math.sin(th)], on: i < v * n / max }); }
          pts.forEach(function (o) { o.z = T3.project(o.p, S.cam, 440, 260)[2]; });
          pts.sort(function (a, b) { return b.z - a.z; });
          pts.forEach(function (o) { dot(c, S, 440, 260, o.p, 7, o.on ? "#3b9bff" : "rgba(170,170,200,.5)"); });
        };
      }, row);
      S.cam.cy = .5;
    });
  }

  /* =============== 4. CHECK-IN (10 features) =============== */
  function kiosk() {
    var f = $("#kiosk"), out = $("#result"); if (!f) return;
    var el = f.elements, hist = LS.g("ks_hist", []), last = Date.now(), speak = LS.g("ks_speak", false);
    if (LS.g("ks_s", "")) el.session.value = LS.g("ks_s", ""); if (LS.g("ks_k", "")) el.kiosk.value = LS.g("ks_k", "");                    // 8 remember session + kiosk
    el.session.onchange = function () { LS.s("ks_s", el.session.value); }; el.kiosk.onchange = function () { LS.s("ks_k", el.kiosk.value); };
    el.token.addEventListener("input", function () {                                                                                      // 6 code auto-format
        if (v.length === 8) setTimeout(function () { if (f.requestSubmit) f.requestSubmit(); else f.dispatchEvent(new Event("submit", { cancelable: true, bubbles: true })); }, 150);
    });
    var panel = f.parentNode, st = h("div", { "class": "stats" }), clock = h("p", { "class": "muted" });
    panel.insertBefore(clock, f); panel.insertBefore(st, out.nextSibling);                                                                // 9 clock + idle timer
    setInterval(function () { clock.textContent = new Date().toLocaleTimeString() + " - last scan " + Math.round((Date.now() - last) / 1000) + " s ago"; }, 1000);
    var tools = h("div", { "class": "row" });
    tools.appendChild(btn(speak ? "Voice: on" : "Voice: off", function (e) { speak = !speak; LS.s("ks_speak", speak); e.target.textContent = speak ? "Voice: on" : "Voice: off"; })); // 5 voice
    tools.appendChild(btn("Export CSV", function () {                                                                                     // 7 CSV
      var csv = "time,result,message\n" + hist.map(function (x) { return [x.t, x.c, '"' + x.m.replace(/"/g, "'") + '"'].join(","); }).join("\n");
      var a = h("a", { download: "checkin-history.csv", href: URL.createObjectURL(new Blob([csv], { type: "text/csv" })) }); a.click();
    }));
    tools.appendChild(btn("Clear history", function () { if (confirm("Clear the scan history on this kiosk?")) { hist = []; LS.s("ks_hist", hist); draw(); } }));
    panel.appendChild(tools);
    var ul = h("ul", { "class": "hist" }); panel.appendChild(ul);                                                                         // 3 scan history
    function draw() {
      var c = { ok: 0, warn: 0, bad: 0 }; hist.forEach(function (x) { c[x.c]++; });
      st.innerHTML = "<span>Accepted " + c.ok + "</span><span>Duplicate " + c.warn + "</span><span>Rejected " + c.bad + "</span>";          // 4 counters
      ul.innerHTML = hist.slice(-30).reverse().map(function (x) { return "<li>" + x.t + " - " + x.m.replace(/</g, "&lt;") + "</li>"; }).join("");
    }
    new MutationObserver(function () {
      var m = out.textContent.trim(); if (!m) return;
      var c = out.classList.contains("ok") ? "ok" : out.classList.contains("warn") ? "warn" : "bad";
      hist.push({ t: new Date().toLocaleTimeString(), c: c, m: m }); LS.s("ks_hist", hist.slice(-300)); last = Date.now(); draw();
      beep(c === "ok" ? 988 : c === "warn" ? 520 : 220, c === "ok" ? 160 : 320);                                                           // 1 sound
      if (navigator.vibrate) navigator.vibrate(c === "ok" ? 120 : [200, 80, 200]);                                                          // 2 vibrate + full-screen flash
      var fl = h("div", { "class": "flashfull" }); fl.style.background = c === "ok" ? "#2c6" : c === "warn" ? "#fb0" : "#d61f45"; D.body.appendChild(fl); setTimeout(function () { fl.remove(); }, 450);
      if (speak && window.speechSynthesis) speechSynthesis.speak(new SpeechSynthesisUtterance(c === "ok" ? "Welcome " + (m.split(" - ")[1] || "") : "Check again"));
    }).observe(out, { childList: true });
    var quick = h("div", { "class": "panel" }, "<b>No code? Pick the person</b>"), qs = h("input", { placeholder: "Search name or ID" }), ql = h("ul", { "class": "hist" }), people = [];
    quick.appendChild(qs); quick.appendChild(ql); panel.insertBefore(quick, tools);
    var csrf = ($('meta[name="csrf"]') || {}).content;
    function qdraw() {
      var q = qs.value.toLowerCase(); ql.innerHTML = "";
      people.filter(function (p) { return !q || (p.name + " " + p.sid).toLowerCase().indexOf(q) > -1; }).forEach(function (p) {
        var li = h("li", {}, (p.name + " (" + p.sid + ") ").replace(/</g, "&lt;"));
        li.appendChild(p.done ? h("b", {}, "\u2714 in") : btn("Check in", function () { qgo(p); }, "btn"));
        ql.appendChild(li);
      });
      if (!ql.children.length) ql.innerHTML = "<li>No registered people for this session yet.</li>";
    }
    function qload() { fetch("/api/sessions/" + el.session.value + "/roster", { credentials: "same-origin" }).then(function (r) { return r.json(); }).then(function (d) { people = d.people || []; qdraw(); }).catch(function () {}); }
    function qgo(p) {
      fetch("/api/checkin/manual", { method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf }, body: JSON.stringify({ reg: p.rpid }) })
        .then(function (r) { return r.json(); })
        .then(function (d) { out.className = "flash " + (d.code === "accepted" ? "ok" : d.code === "duplicate" ? "warn" : "bad"); out.textContent = d.message + (d.name ? " - " + d.name : ""); qload(); })
        .catch(function () { out.className = "flash bad"; out.textContent = "Disconnected. Try again."; });
    }
    qs.oninput = qdraw; el.session.addEventListener("change", qload); qload(); setInterval(qload, 10000);
    draw();
    needT3(function () {                                                                                                                    // 10 3D radial gauge (24 cubes light up) + pulse
      var S = scene(panel, 440, 260, function (fc) {
        var n = Math.min(hist.filter(function (x) { return x.c === "ok"; }).length, 24), pulse = Math.max(0, 1 - (Date.now() - last) / 1500);
        for (var i = 0; i < 24; i++) { var a = i / 24 * 6.2832, on = i < n; slab(fc, [95 * Math.cos(a), 0, 95 * Math.sin(a)], 8, on ? 26 : 8, 8, -a, on ? [60, 220, 130] : [110, 110, 140], on ? .95 : .4); }
        cyl(fc, 0, 0, -20, 20 + pulse * 40, 22, [60, 220, 130], .9);
      }, tools);
      S.cam.cy = .55;
    });
  }

  /* =============== 5. ORGANIZER (10 features) =============== */
  function organizer() {
    var ann = $('input[name="message"]'), title = $('input[name="title"]'), cap = $('input[name="capacity"]'), when = $('input[name="starts_at"]');
    if (ann && title && cap && when) {
      var left = h("small", { "class": "muted" }); ann.parentNode.insertBefore(left, ann.nextSibling);                                      // 2 char counter
      ann.oninput = function () { left.textContent = ann.value.length + " / 140"; }; ann.oninput();
      ann.parentNode.insertBefore(chips(["Lunch at 1 PM", "Session starts in 10 minutes", "Room changed - check the board", "Thank you for coming!"], function (t) { ann.value = t; ann.oninput(); }), ann); // 1 presets
      title.parentNode.appendChild(chips(["Workshop: ", "Hands-on: ", "Talk: ", "Q&A: "], function (t) { title.value = t + title.value.replace(/^[A-Za-z&]+: /, ""); title.focus(); })); // 3 title templates
      cap.parentNode.appendChild(chips(["20", "50", "100", "200"], function (t) { cap.value = t; }));                                         // 4 capacity quick picks
      var d = new Date(); d.setHours(d.getHours() + 1, 0, 0, 0); if (!when.value) when.value = new Date(d - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 16); // 5 next-hour default
      var cards = $$(".cards .card"), items = [];
      cards.forEach(function (c) {
        var m = /(\d+) in \/ (\d+) registered \/ (\d+) seats/.exec(c.textContent) || [0, 0, 0, 0]; items.push({ a: +m[3], b: +m[1], r: +m[2] });
        c.appendChild(btn("Duplicate", function (e) { e.preventDefault(); e.stopPropagation(); title.value = $("h3", c).textContent + " (copy)"; cap.value = m[3]; title.scrollIntoView(); title.focus(); })); // 6 duplicate
      });
      if (cards.length) {
        var cbox = $(".cards"), sf = h("input", { placeholder: "Search sessions" });                                                        // 7 search
        sf.oninput = function () { cards.forEach(function (c) { c.classList.toggle("hide", c.textContent.toLowerCase().indexOf(sf.value.toLowerCase()) < 0); }); };
        cbox.parentNode.insertBefore(sf, cbox);
        needT3(function () { tanks(cbox.parentNode, items, sf); });                                                         // 10 3D registered vs seats
      }
    }
    var rev = $('form[action*="revoke-codes"]');                                                                                           // 8 safety confirm
    if (rev) rev.addEventListener("submit", function (e) { if (!confirm("Revoke ALL codes for this session?")) e.preventDefault(); });
    var tb = $("table"); if (tb && /^\/organizer\/sessions\/./.test(P)) {
      var rows = $$("tr", tb).slice(1), sec = tb.parentNode, tot = rows.length, inn = rows.filter(function (r) { var c = r.cells[4]; return c && c.textContent.trim() !== "-" && r.cells.length > 4; }).length;
      var rf = h("input", { placeholder: "Search roster" }); rf.oninput = function () { rows.forEach(function (r) { r.classList.toggle("hide", r.textContent.toLowerCase().indexOf(rf.value.toLowerCase()) < 0); }); };
      var meta = h("div", { "class": "row" }, "<b>Attendance " + inn + " / " + tot + " (" + (tot ? Math.round(inn / tot * 100) : 0) + "%)</b>");
      meta.appendChild(btn("Copy join link", function () { copy(location.origin + "/sessions/" + P.split("/").pop(), "Join link copied"); }));   // 9 join link + print + stats
      meta.appendChild(btn("Print roster", function () { window.print(); }));
      sec.insertBefore(rf, tb); sec.insertBefore(meta, rf);
      var capv = +($('input[name="capacity"]') || { value: tot }).value || tot;
      needT3(function () { tanks(sec, [{ a: capv, r: tot, b: inn }], rf); });
    }
  }

  function go() {
    if (/^\/register/.test(P)) register();
    else if (/^\/my-pass/.test(P)) { passPage(); passList(); }
    else if (/^\/sessions/.test(P)) { sessions(); sessionDetail(); }
    else if (/^\/check-in/.test(P)) kiosk();
    else if (/^\/organizer/.test(P)) organizer();
  }
  if (D.readyState === "loading") D.addEventListener("DOMContentLoaded", go); else go();
})();