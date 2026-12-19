"use strict";
/* EventSync PLUS v5 - 50 features + 3D in every section.
   v3: 3D never disappears (own fallback engine), every feature is guarded (one error cannot kill the rest),
   old Sessions filter form hidden, UI polish, version marker for debugging. */
(function () {
  var D = document, P = location.pathname;
  var $ = function (s, r) { return (r || D).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || D).querySelectorAll(s)); };
  var LS = {
    g: function (k, d) { try { var v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } },
    s: function (k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
  };
  window.PLUS_LITE = LS.g("lite", false);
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
  function toast(m) {
    var t = h("div", { "class": "toast" }, String(m).replace(/</g, "&lt;")); D.body.appendChild(t);
    setTimeout(function () { t.remove(); }, 1800);
  }
  function copy(txt, note) {
    var done = function () { toast(note || "Copied"); };
    if (navigator.clipboard) navigator.clipboard.writeText(txt).then(done, done);
    else { var t = h("textarea"); t.value = txt; D.body.appendChild(t); t.select(); try { D.execCommand("copy"); } catch (e) {} t.remove(); done(); }
  }
  function safe(name, fn) { try { fn(); } catch (e) { console.error("plus.js [" + name + "]", e); } }

  var css = ".chips{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0}" +
    ".chip{font:inherit;font-size:14px;padding:7px 14px;border-radius:999px;border:1px solid var(--line);background:var(--card);color:var(--ink);cursor:pointer}" +
    ".chip:hover{border-color:var(--a)}" +
    ".chip.on{background:linear-gradient(135deg,var(--a),var(--b));color:#fff;border-color:transparent}" +
    ".p3d{display:block;margin:8px auto;max-width:100%;cursor:grab;border-radius:14px;background:radial-gradient(circle at 50% 30%,#232d63,#0a0e22);touch-action:none}" +
    ".toast{position:fixed;bottom:24px;left:50%;transform:translateX(-50%);background:#172046;color:#fff;padding:10px 18px;border-radius:20px;z-index:99}" +
    ".meter{height:8px;border-radius:6px;background:var(--line);overflow:hidden}.meter i{display:block;height:100%;width:0;background:linear-gradient(90deg,#f43,#fb0,#2c6);transition:width .3s}" +
    ".rules{list-style:none;padding:0;margin:0;font-size:13px}.rules li.ok{color:#10802f}.rules li:before{content:'\\25CB  '}.rules li.ok:before{content:'\\2714  '}" +
    ".warnline{color:#b36b00;font-size:13px}.sw{display:inline-block;width:26px;height:26px;border-radius:50%;border:2px solid #fff;box-shadow:0 0 0 1px var(--line);cursor:pointer;margin-right:6px}" +
    ".blur{filter:blur(12px)}.bright{background:#fff!important;color:#000!important}.star{position:absolute;right:12px;top:10px;font-size:22px;background:none;border:0;cursor:pointer;color:#c90}" +
    ".cards.list{grid-template-columns:1fr}.card{position:relative}.dot{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px}" +
    ".flashfull{position:fixed;inset:0;z-index:90;opacity:.55;pointer-events:none}.offline{background:#d61f45;color:#fff;text-align:center;padding:6px}" +
    ".hist{max-height:220px;overflow:auto;font-size:13px;padding:0;list-style:none}.hist li{padding:4px 0;border-bottom:1px solid var(--line)}.stats{display:flex;gap:10px;flex-wrap:wrap}.stats span{margin-right:8px;padding:4px 12px;border-radius:14px;background:var(--line)}" +
    ".top nav a{padding:8px 12px;border-radius:10px}.top nav a.active{background:var(--line);color:var(--a);font-weight:600}" +
    ".tbl{overflow-x:auto;-webkit-overflow-scrolling:touch}.tbl table{min-width:480px}" +
    "#cube{width:120px!important;height:auto!important;display:block;margin:0 auto}" +
    "@media(max-width:600px){.hero h1{font-size:30px}.hero+.cards{grid-template-columns:1fr 1fr;gap:12px}.hero+.cards .card{padding:14px}th,td{padding:6px 4px;font-size:12px}}";
  D.head.appendChild(h("style", {}, css));

  /* ---------- 3D engine: use the project's T3 if it exists, otherwise our own fallback ---------- */
  function installFallback() {
    if (typeof T3 !== "undefined") return;
    window.T3 = {
      project: function (p, cam, w, ht) {
        var cy = Math.cos(cam.yaw), sy = Math.sin(cam.yaw), cp = Math.cos(cam.pitch), sp = Math.sin(cam.pitch);
        var x = p[0] * cy - p[2] * sy, z = p[0] * sy + p[2] * cy;
        var y = p[1] * cp - z * sp, z2 = p[1] * sp + z * cp;
        var k = 420 * (cam.zoom || 1) / Math.max(60, z2 + 420);
        return [w / 2 + x * k, ht * (cam.cy == null ? .6 : cam.cy) - y * k, z2];
      },
      draw: function (ctx, faces, cam) {
        var w = ctx.canvas.width, ht = ctx.canvas.height;
        var pf = faces.map(function (f) {
          var q = f.p.map(function (p) { return T3.project(p, cam, w, ht); });
          var z = 0; q.forEach(function (a) { z += a[2]; });
          return { q: q, z: z / q.length, f: f };
        }).sort(function (a, b) { return b.z - a.z; });
        pf.forEach(function (o) {
          var s = o.f.s == null ? 1 : o.f.s, r = o.f.rgb || [120, 120, 255];
          ctx.beginPath();
          o.q.forEach(function (a, i) { if (i) ctx.lineTo(a[0], a[1]); else ctx.moveTo(a[0], a[1]); });
          ctx.closePath();
          ctx.globalAlpha = o.f.a == null ? 1 : o.f.a;
          ctx.fillStyle = "rgb(" + r.map(function (c) { return Math.max(0, Math.min(255, Math.round(c * s))); }).join(",") + ")";
          ctx.fill(); ctx.globalAlpha = 1;
          ctx.strokeStyle = "rgba(255,255,255,.12)"; ctx.stroke();
        });
      }
    };
  }
  function needT3(cb) {
    if (typeof T3 !== "undefined") return cb();
    var a = $('script[src*="app.js"]'), src = a ? a.src.replace("app.js", "three.js") : "/static/three.js";
    if ($('script[src*="three.js"]')) {          /* script tag exists but T3 not ready yet */
      var tries = 0, t = setInterval(function () {
        if (typeof T3 !== "undefined") { clearInterval(t); cb(); }
        else if (++tries > 20) { clearInterval(t); installFallback(); cb(); }
      }, 100);
      return;
    }
    var s = h("script", { src: src });
    s.onload = function () { if (typeof T3 === "undefined") installFallback(); cb(); };
    s.onerror = function () { installFallback(); cb(); };
    D.head.appendChild(s);
  }
  function scene(parent, w, ht, draw, before, fixed) {
    var c = h("canvas", { width: w, height: ht, "aria-label": "3D view" }); c.className = "p3d";
    if (before) parent.insertBefore(c, before); else parent.appendChild(c);
    var ctx = c.getContext("2d"), S = { c: c, cam: { yaw: .6, pitch: .55, zoom: 1, cy: .72 } }, drag = null, auto = true, dead = false;
    c.onmousedown = function (e) { drag = e.clientX; auto = false; };
    addEventListener("mouseup", function () { drag = null; auto = true; });
    c.onmousemove = function (e) { if (drag != null) { S.cam.yaw += (e.clientX - drag) * .01; drag = e.clientX; } };
    c.ontouchstart = function (e) { drag = e.touches[0].clientX; auto = false; };
    c.ontouchmove = function (e) { if (drag != null) { S.cam.yaw += (e.touches[0].clientX - drag) * .01; drag = e.touches[0].clientX; } };
    c.ontouchend = function () { drag = null; auto = true; };
    c.onwheel = function (e) { e.preventDefault(); S.cam.zoom = Math.max(.5, Math.min(2.5, S.cam.zoom - e.deltaY * .001)); };
    var lastDraw = -1000;
    (function f(t) {
      if (dead) return;
      if (window.PLUS_LITE && t - lastDraw < 700) { requestAnimationFrame(f); return; }
      lastDraw = t;
      try {
        var faces = [], post = draw(faces, t / 1000, S);
        ctx.clearRect(0, 0, w, ht); if (auto && !fixed && !window.PLUS_LITE) S.cam.yaw += .008;
        T3.draw(ctx, faces, S.cam); if (post) post(ctx);
      } catch (e) { dead = true; console.error("plus.js [3D]", e); return; }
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
  function tanks(parent, items, before) {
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

  /* =============== 1. REGISTER =============== */
  function register() {
    var f = $("form.stack"); if (!f || !f.elements.password) return;
    var n = f.elements.display_name, s = f.elements.student_id, p = f.elements.password, col = [110, 80, 255], score = 0;
    var pl = p.parentNode;
    pl.appendChild(btn("Show password", function (e) { p.type = p.type === "password" ? "text" : "password"; e.target.textContent = p.type === "password" ? "Show password" : "Hide password"; }));
    var cap = h("div", { "class": "warnline hide" }, "Caps Lock is ON"); pl.appendChild(cap);
    p.addEventListener("keyup", function (e) { cap.classList.toggle("hide", !(e.getModifierState && e.getModifierState("CapsLock"))); });
    var meter = h("div", { "class": "meter" }, "<i></i>"), rules = h("ul", { "class": "rules" }, "<li>8 or more characters</li><li>a letter</li><li>a number</li><li>12+ characters = extra strong</li>");
    pl.appendChild(meter); pl.appendChild(rules);
    pl.appendChild(btn("Make a strong password", function () {
      var a = "abcdefghijkmnopqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789!@#$%", x = new Uint32Array(14); crypto.getRandomValues(x);
      p.value = Array.prototype.map.call(x, function (v) { return a[v % a.length]; }).join("") + "a1"; p.type = "text"; upd();
    }));
    n.addEventListener("blur", function () { n.value = n.value.replace(/\s+/g, " ").trim().replace(/\b[a-z]/g, function (c) { return c.toUpperCase(); }); upd(); });
    var cnt = h("small", { "class": "muted" }); s.parentNode.appendChild(cnt);
    s.addEventListener("input", function () { s.value = s.value.replace(/[^A-Za-z0-9_-]/g, ""); cnt.textContent = s.value.length + " / 20 (letters, numbers, - _)"; upd(); });
    var prog = h("div", { "class": "meter" }, "<i></i>"); f.insertBefore(prog, f.firstChild);
    var d = LS.g("reg_draft", {}); if (!n.value && d.n) n.value = d.n; if (!s.value && d.s) s.value = d.s;
    var sw = h("div", {}, "Badge colour: ");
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
    needT3(function () {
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

  /* =============== 2. MY PASS =============== */
  function passPage() {
    var pass = $("#pass"); if (!pass) return;
    var tok = $("#token"), qr = $("#qr"), msg = $("#msg"), cnt = $("#count"), left = 0, row = h("div", { "class": "row" });
    pass.insertBefore(row, tok.nextSibling);
    row.appendChild(btn("Copy code", function () { copy(tok.textContent.replace("-", ""), "Code copied"); }));
    row.appendChild(btn("Hide / show", function () { tok.classList.toggle("blur"); qr.classList.toggle("blur"); }));
    row.appendChild(btn("Full screen", function () { (pass.requestFullscreen || pass.webkitRequestFullscreen).call(pass); }));
    row.appendChild(btn("Bright mode", function () { pass.classList.toggle("bright"); }));
    row.appendChild(btn("Save as image", function () {
      var c = h("canvas", { width: 600, height: 760 }), x = c.getContext("2d");
      x.fillStyle = "#fff"; x.fillRect(0, 0, 600, 760); x.fillStyle = "#172046"; x.textAlign = "center";
      x.font = "bold 30px Segoe UI"; x.fillText($("h1", pass).textContent, 300, 60);
      try { x.drawImage(qr, 100, 100, 400, 400); } catch (e) {}
      x.font = "bold 56px Consolas"; x.fillText(tok.textContent, 300, 590); x.font = "18px Segoe UI"; x.fillText("EventSync pass - code changes every 45 s", 300, 650);
      var a = h("a", { download: "my-pass.png", href: c.toDataURL("image/png") }); a.click();
    }));
    row.appendChild(btn("Share", function () {
      var t = $("h1", pass).textContent + " - " + $("p", pass).textContent;
      if (navigator.share) navigator.share({ title: "EventSync", text: t }).catch(function () {}); else copy(t, "Details copied");
    }));
    var off = h("div", { "class": "offline hide" }, "You are offline - the code will refresh when the network returns"); D.body.insertBefore(off, D.body.firstChild);
    function net() { off.classList.toggle("hide", navigator.onLine); } addEventListener("online", net); addEventListener("offline", net); net();
    var done = false;
    new MutationObserver(function () {
      if (!done && /checked in/i.test(msg.textContent)) { done = true; beep(880, 200); setTimeout(function () { beep(1175, 300); }, 220); if (navigator.vibrate) navigator.vibrate([200, 100, 200]); }
    }).observe(msg, { childList: true });
    try { if (navigator.wakeLock) navigator.wakeLock.request("screen").catch(function () {}); } catch (e) {}
    needT3(function () {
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

  /* =============== 3. SESSIONS =============== */
  function sessions() {
    var box = $(".cards"), cards = $$(".cards .card");
    if (!box || !cards.length || P.replace(/\/$/, "") !== "/sessions") return;
    var oldForm = $('form[method="get"]'); if (oldForm) oldForm.classList.add("hide");   /* instant search replaces the old form */
    var info = cards.map(function (c, i) {
      var pr = $("progress", c) || { max: 1, value: 0 };
      return { c: c, i: i, t: $("h3", c).textContent, max: +pr.max, v: +pr.value, mine: !!$("b", c), href: c.getAttribute("href") };
    });
    var favs = LS.g("fav", []), mode = "all", q = "", sort = "time";
    var bar = h("div", { "class": "row" }), si = h("input", { placeholder: "Instant search  ( / )" }), so = h("select", {}, "<option value='time'>Sort: time</option><option value='seats'>Sort: seats left</option><option value='title'>Sort: A to Z</option>");
    var cntEl = h("span", { "class": "muted" }); bar.appendChild(si); bar.appendChild(so); bar.appendChild(cntEl);
    bar.appendChild(btn("Grid / list", function () { box.classList.toggle("list"); }));
    var ch = chips(["all", "open", "full", "mine", "\u2605 favourites"], function (t) { mode = t; apply(); });
    box.parentNode.insertBefore(bar, box); box.parentNode.insertBefore(ch, box);
    info.forEach(function (o) {
      var pct = o.max ? o.v / o.max : 0, d = h("span", { "class": "dot" }); d.style.background = pct >= 1 ? "#d61f45" : pct > .7 ? "#f0a000" : "#2c6";
      $("h3", o.c).insertBefore(d, $("h3", o.c).firstChild);
      var s = h("button", { type: "button", "class": "star", title: "Favourite" }, favs.indexOf(o.href) > -1 ? "\u2605" : "\u2606");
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
    D.addEventListener("keydown", function (e) { if (e.key === "/" && D.activeElement.tagName !== "INPUT") { e.preventDefault(); si.focus(); } });
    apply();
    needT3(function () {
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
    row.appendChild(btn("Copy link", function () { copy(location.href, "Link copied"); }));
    row.appendChild(btn("Share", function () { if (navigator.share) navigator.share({ title: $("h1", pn).textContent, url: location.href }).catch(function () {}); else copy(location.href, "Link copied"); }));
    pn.appendChild(row);
    needT3(function () {
      var n = Math.max(1, Math.min(max, 120));
      var S = scene(pn, 440, 260, function () {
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

  /* =============== 4. CHECK-IN =============== */
  function kiosk() {
    var f = $("#kiosk"), out = $("#result"); if (!f) return;
    var el = f.elements, hist = LS.g("ks_hist", []), last = Date.now(), speak = LS.g("ks_speak", false);
    if (LS.g("ks_s", "")) el.session.value = LS.g("ks_s", ""); if (LS.g("ks_k", "")) el.kiosk.value = LS.g("ks_k", "");
    el.session.onchange = function () { LS.s("ks_s", el.session.value); }; el.kiosk.onchange = function () { LS.s("ks_k", el.kiosk.value); };
    el.token.addEventListener("input", function () {
      var v = el.token.value.replace(/[^A-Za-z0-9]/g, "");
      if (v.length === 8) setTimeout(function () { if (f.requestSubmit) f.requestSubmit(); else f.dispatchEvent(new Event("submit", { cancelable: true, bubbles: true })); }, 150);
    });
    var panel = f.parentNode, st = h("div", { "class": "stats" }), clock = h("p", { "class": "muted" });
    panel.insertBefore(clock, f); panel.insertBefore(st, out.nextSibling);
    setInterval(function () { clock.textContent = new Date().toLocaleTimeString() + " - last scan " + Math.round((Date.now() - last) / 1000) + " s ago"; }, 1000);
    var tools = h("div", { "class": "row" });
    tools.appendChild(btn(speak ? "Voice: on" : "Voice: off", function (e) { speak = !speak; LS.s("ks_speak", speak); e.target.textContent = speak ? "Voice: on" : "Voice: off"; }));
    tools.appendChild(btn("Export CSV", function () {
      var csv = "time,result,message\n" + hist.map(function (x) { return [x.t, x.c, '"' + x.m.replace(/"/g, "'") + '"'].join(","); }).join("\n");
      var a = h("a", { download: "checkin-history.csv", href: URL.createObjectURL(new Blob([csv], { type: "text/csv" })) }); a.click();
    }));
    tools.appendChild(btn("Clear history", function () { if (confirm("Clear the scan history on this kiosk?")) { hist = []; LS.s("ks_hist", hist); draw(); } }));
    panel.appendChild(tools);
    var ul = h("ul", { "class": "hist" }); panel.appendChild(ul);
    function draw() {
      var c = { ok: 0, warn: 0, bad: 0 }; hist.forEach(function (x) { c[x.c]++; });
      st.innerHTML = "<span>Accepted " + c.ok + "</span><span>Duplicate " + c.warn + "</span><span>Rejected " + c.bad + "</span>";
      ul.innerHTML = hist.slice(-30).reverse().map(function (x) { return "<li>" + x.t + " - " + x.m.replace(/</g, "&lt;") + "</li>"; }).join("");
    }
    new MutationObserver(function () {
      var m = out.textContent.trim(); if (!m) return;
      var c = out.classList.contains("ok") ? "ok" : out.classList.contains("warn") ? "warn" : "bad";
      hist.push({ t: new Date().toLocaleTimeString(), c: c, m: m }); LS.s("ks_hist", hist.slice(-300)); last = Date.now(); draw();
      beep(c === "ok" ? 988 : c === "warn" ? 520 : 220, c === "ok" ? 160 : 320);
      if (navigator.vibrate) navigator.vibrate(c === "ok" ? 120 : [200, 80, 200]);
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
    needT3(function () {
      var S = scene(panel, 440, 260, function (fc) {
        var n = Math.min(hist.filter(function (x) { return x.c === "ok"; }).length, 24), pulse = Math.max(0, 1 - (Date.now() - last) / 1500);
        for (var i = 0; i < 24; i++) { var a = i / 24 * 6.2832, on = i < n; slab(fc, [95 * Math.cos(a), 0, 95 * Math.sin(a)], 8, on ? 26 : 8, 8, -a, on ? [60, 220, 130] : [110, 110, 140], on ? .95 : .4); }
        cyl(fc, 0, 0, -20, 20 + pulse * 40, 22, [60, 220, 130], .9);
      }, tools);
      S.cam.cy = .55;
    });
  }

  /* =============== 5. ORGANIZER =============== */
  function organizer() {
    var ann = $('input[name="message"]'), title = $('input[name="title"]'), cap = $('input[name="capacity"]'), when = $('input[name="starts_at"]');
    if (ann && title && cap && when) {
      var left = h("small", { "class": "muted" }); ann.parentNode.insertBefore(left, ann.nextSibling);
      ann.oninput = function () { left.textContent = ann.value.length + " / 140"; }; ann.oninput();
      ann.parentNode.insertBefore(chips(["Lunch at 1 PM", "Session starts in 10 minutes", "Room changed - check the board", "Thank you for coming!"], function (t) { ann.value = t; ann.oninput(); }), ann);
      title.parentNode.appendChild(chips(["Workshop: ", "Hands-on: ", "Talk: ", "Q&A: "], function (t) { title.value = t + title.value.replace(/^[A-Za-z&]+: /, ""); title.focus(); }));
      cap.parentNode.appendChild(chips(["20", "50", "100", "200"], function (t) { cap.value = t; }));
      var d = new Date(); d.setHours(d.getHours() + 1, 0, 0, 0); if (!when.value) when.value = new Date(d - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 16);
      var cards = $$(".cards .card"), items = [];
      cards.forEach(function (c) {
        var m = /(\d+) in \/ (\d+) registered \/ (\d+) seats/.exec(c.textContent) || [0, 0, 0, 0]; items.push({ a: +m[3], b: +m[1], r: +m[2] });
        c.appendChild(btn("Duplicate", function (e) { e.preventDefault(); e.stopPropagation(); title.value = $("h3", c).textContent + " (copy)"; cap.value = m[3]; title.scrollIntoView(); title.focus(); }));
      });
      if (cards.length) {
        var cbox = $(".cards"), sf = h("input", { placeholder: "Search sessions" });
        sf.oninput = function () { cards.forEach(function (c) { c.classList.toggle("hide", c.textContent.toLowerCase().indexOf(sf.value.toLowerCase()) < 0); }); };
        cbox.parentNode.insertBefore(sf, cbox);
        needT3(function () { tanks(cbox.parentNode, items, sf); });
      }
    }
    var rev = $('form[action*="revoke-codes"]');
    if (rev) rev.addEventListener("submit", function (e) { if (!confirm("Revoke ALL codes for this session?")) e.preventDefault(); });
    var tb = $("table"); if (tb && /^\/organizer\/sessions\/./.test(P)) {
      var rows = $$("tr", tb).slice(1), sec = tb.parentNode, tot = rows.length, inn = rows.filter(function (r) { var c = r.cells[4]; return c && c.textContent.trim() !== "-" && r.cells.length > 4; }).length;
      var rf = h("input", { placeholder: "Search roster" }); rf.oninput = function () { rows.forEach(function (r) { r.classList.toggle("hide", r.textContent.toLowerCase().indexOf(rf.value.toLowerCase()) < 0); }); };
      var meta = h("div", { "class": "row" }, "<b>Attendance " + inn + " / " + tot + " (" + (tot ? Math.round(inn / tot * 100) : 0) + "%)</b>");
      meta.appendChild(btn("Copy join link", function () { copy(location.origin + "/sessions/" + P.split("/").pop(), "Join link copied"); }));
      meta.appendChild(btn("Print roster", function () { window.print(); }));
      sec.insertBefore(rf, tb); sec.insertBefore(meta, rf);
      var capv = +($('input[name="capacity"]') || { value: tot }).value || tot;
      needT3(function () { tanks(sec, [{ a: capv, r: tot, b: inn }], rf); });
    }
  }

  /* =============== SITE-WIDE POLISH =============== */
  function polish() {
    var path = P.replace(/\/$/, "") || "/";
    $$(".top nav a").forEach(function (a) {
      var p = a.pathname.replace(/\/$/, "") || "/";
      if (p === path || (p !== "/" && path.indexOf(p + "/") === 0)) { a.classList.add("active"); a.setAttribute("aria-current", "page"); }
    });
    $$("main table").forEach(function (t) {
      if (t.parentElement.classList.contains("tbl")) return;
      var w = h("div", { "class": "tbl" }); t.parentNode.insertBefore(w, t); w.appendChild(t);
    });
  }

  window.ESX = { $: $, $$: $$, h: h, btn: btn, chips: chips, LS: LS, toast: toast, copy: copy, safe: safe, needT3: needT3, scene: scene, slab: slab, cyl: cyl, dot: dot, tanks: tanks };

  function go() {
    D.documentElement.setAttribute("data-plus", "3");
    console.log("EventSync plus.js v3 base loaded on " + P);
    safe("polish", polish);
    if (/^\/register/.test(P)) safe("register", register);
    else if (/^\/my-pass/.test(P)) { safe("passPage", passPage); safe("passList", passList); }
    else if (/^\/sessions/.test(P)) { safe("sessions", sessions); safe("sessionDetail", sessionDetail); }
    else if (/^\/check-in/.test(P)) safe("kiosk", kiosk);
    else if (/^\/organizer/.test(P)) safe("organizer", organizer);
  }
  if (D.readyState === "loading") D.addEventListener("DOMContentLoaded", go); else go();
})();

/* =====================================================================================
   EXTRA v4: 3D on the remaining pages, strong URLs, and 5 user-friendly features
   ===================================================================================== */
(function () {
  var X = window.ESX; if (!X) return;
  var $ = X.$, $$ = X.$$, h = X.h, btn = X.btn, LS = X.LS, toast = X.toast, copy = X.copy, safe = X.safe;
  var needT3 = X.needT3, scene = X.scene, slab = X.slab, cyl = X.cyl, dot = X.dot;
  var D = document, P = location.pathname;

  D.head.appendChild(h("style", {},
    ".legend{text-align:center;font-size:12px;color:var(--muted);margin:0 0 10px}" +
    ".fab{position:fixed;right:14px;bottom:18px;display:flex;flex-direction:column;gap:8px;z-index:80}" +
    ".fab button{width:44px;height:44px;border-radius:50%;border:0;background:linear-gradient(135deg,var(--a),var(--b));color:#fff;font:bold 18px inherit;cursor:pointer;box-shadow:0 6px 16px rgba(60,60,200,.35)}" +
    ".modal{position:fixed;inset:0;background:rgba(10,14,36,.6);z-index:100;display:flex;align-items:center;justify-content:center;padding:16px}" +
    ".modal .box{background:var(--card);color:var(--ink);border-radius:16px;max-width:460px;width:100%;max-height:85vh;overflow:auto;padding:20px}" +
    ".modal li{margin:6px 0}" +
    ".cd{display:inline-block;margin:2px 0 6px;padding:2px 10px;border-radius:12px;font-size:12px;background:#d8f6e3;color:#10602f}" +
    ".cd.soon{background:#fff0c7;color:#6b4b00}.cd.end{background:var(--line);color:var(--muted)}" +
    ".steps{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px;margin:10px 0}" +
    ".steps div{background:var(--bg);border:1px solid var(--line);border-radius:12px;padding:10px;font-size:14px}" +
    ".steps b{display:block;color:var(--a);font-size:20px}" +
    "@media print{.fab,.p3d,.legend,.modal{display:none!important}}"));

  /* ================= STRONG URLs ================= */
  function urlGuard() {
    /* 1. always HTTPS on a real host */
    if (location.protocol === "http:" && !/^(localhost|127\.|192\.168\.|10\.)/.test(location.hostname)) {
      location.replace("https://" + location.host + location.pathname + location.search + location.hash);
      return true;
    }
    var u = new URL(location.href), dirty = false;
    /* 2. strip tracking junk from the address bar */
    ["utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content", "fbclid", "gclid"].forEach(function (k) {
      if (u.searchParams.has(k)) { u.searchParams.delete(k); dirty = true; }
    });
    /* 3. "next" must be a same-site path (blocks open-redirect links) */
    var nx = u.searchParams.get("next");
    if (nx && !/^\/(?![\/\\])/.test(nx)) {
      u.searchParams.delete("next"); dirty = true;
      $$('form input[name="next"]').forEach(function (i) { i.value = "/"; });
    }
    if (dirty) history.replaceState(null, "", u.pathname + u.search + u.hash);
    /* 4. outside links can never touch this page */
    $$("a[href]").forEach(function (a) {
      if (a.host && a.host !== location.host) { a.rel = "noopener noreferrer"; a.target = "_blank"; }
    });
    return false;
  }
  /* 5. sessions filters live in the URL: /sessions?q=flask&f=open&s=seats  (shareable, survives refresh) */
  function sessionsUrl() {
    if (P.replace(/\/$/, "") !== "/sessions") return;
    var si = $('input[placeholder^="Instant search"]'), opt = $('select option[value="seats"]'), so = opt && opt.parentNode, box = $(".chips");
    if (!si || !box) return;
    var u = new URL(location.href);
    var q = (u.searchParams.get("q") || "").slice(0, 40).replace(/[<>"']/g, ""), f = u.searchParams.get("f") || "", s = u.searchParams.get("s") || "";
    if (q) { si.value = q; si.dispatchEvent(new Event("input")); }
    if (so && /^(time|seats|title)$/.test(s)) { so.value = s; so.dispatchEvent(new Event("change")); }
    if (f) {
      var m = $$(".chip", box).filter(function (b) { return b.textContent.replace("\u2605 ", "") === f; })[0];
      if (m) m.click();
    }
    function put(v, k, val) { if (val) v.searchParams.set(k, val); else v.searchParams.delete(k); }
    function sync() {
      var v = new URL(location.href), cur = $(".chip.on", box);
      put(v, "q", si.value.trim()); put(v, "s", so && so.value !== "time" ? so.value : "");
      put(v, "f", cur && cur.textContent !== "all" ? cur.textContent.replace("\u2605 ", "") : "");
      history.replaceState(null, "", v.pathname + v.search);
    }
    si.addEventListener("input", sync); if (so) so.addEventListener("change", sync);
    box.addEventListener("click", function () { setTimeout(sync, 0); });
  }
  /* 6. one-tap clean share link in the header */
  function shareBtn() {
    var r = $(".top .right"); if (!r) return;
    r.insertBefore(btn("Share link", function () {
      var url = location.origin + location.pathname + location.search;
      if (navigator.share) navigator.share({ title: D.title, url: url }).catch(function () {}); else copy(url, "Link copied");
    }), r.firstChild);
  }

  /* ================= 3D on the remaining pages ================= */
  function lockGeom(f, col) {
    slab(f, [0, -12, 0], 40, 28, 18, 0, col, .95);
    slab(f, [-24, 28, 0], 5, 22, 5, 0, [205, 205, 220], .95);
    slab(f, [24, 28, 0], 5, 22, 5, 0, [205, 205, 220], .95);
    slab(f, [0, 52, 0], 29, 5, 5, 0, [205, 205, 220], .95);
    slab(f, [0, -12, 19.5], 4, 8, 1, 0, [30, 30, 50], 1);
  }
  function bars3d(parent, data, before) {
    var n = data.length, mx = Math.max.apply(null, data.map(function (d) { return d.v; }).concat(1)), gap = Math.min(90, 560 / n);
    return scene(parent, 720, 280, function (f, t, S) {
      data.forEach(function (d, i) {
        var x = (i - (n - 1) / 2) * gap, H = 10 + d.v / mx * 120;
        slab(f, [x, -60 + H / 2, 0], 18, H / 2, 18, 0, d.c || [110, 80, 255], .95);
      });
      return function (c) {
        c.fillStyle = "#fff"; c.font = "12px Segoe UI"; c.textAlign = "center";
        data.forEach(function (d, i) {
          var x = (i - (n - 1) / 2) * gap, H = 10 + d.v / mx * 120, q = T3.project([x, -60 + H + 14, 0], S.cam, 720, 280);
          c.fillText(d.t + ": " + d.v, q[0], q[1]);
        });
      };
    }, before);
  }
  /* login: lock turns green as the password gets long enough */
  function login3d() {
    var pw = $('input[name="password"]'); if (!pw || $('input[name="display_name"]') || !pw.form) return;
    var f = pw.form;
    needT3(function () {
      var S = scene(f.parentNode, 460, 220, function (fc) {
        var n = pw.value.length;
        lockGeom(fc, n >= 8 ? [60, 200, 130] : n > 0 ? [240, 170, 40] : [110, 80, 255]);
      }, f);
      S.cam.cy = .55;
    });
  }
  /* profile: joined vs attended towers */
  function profile3d() {
    if (!/^\/profile/.test(P)) return;
    var m = /joined:\s*(\d+)[\s\S]*?attended:\s*(\d+)/i.exec(($("main") || {}).textContent || ""); if (!m) return;
    var host = $("main .panel") || $("main");
    needT3(function () { bars3d(host, [{ t: "Joined", v: +m[1], c: [60, 150, 255] }, { t: "Attended", v: +m[2], c: [60, 200, 130] }], host.firstChild); });
  }
  /* audit log: bars per kind of action */
  function audit3d() {
    var tb = $("table"); if (!tb || !(/audit/i.test(P) || /audit/i.test(($("h1") || {}).textContent || ""))) return;
    var kinds = ["register", "login", "join", "leave", "checkin", "create_session", "revoke", "announce", "password"], cnt = {};
    $$("tbody tr", tb).forEach(function (r) {
      var tx = r.textContent.toLowerCase();
      kinds.forEach(function (k) { if (tx.indexOf(k) > -1) cnt[k] = (cnt[k] || 0) + 1; });
    });
    var data = Object.keys(cnt).map(function (k, i) { return { t: k, v: cnt[k], c: [[110, 80, 255], [60, 150, 255], [60, 200, 130], [240, 170, 40], [220, 60, 90]][i % 5] }; });
    if (!data.length) return;
    needT3(function () { bars3d(tb.parentNode, data, tb); });
  }
  /* certificate: golden trophy with orbiting stars */
  function cert3d() {
    var c = $(".cert"); if (!c) return;
    needT3(function () {
      var S = scene(c, 420, 240, function (f, t, S) {
        var g = [235, 190, 50];
        slab(f, [0, -62, 0], 32, 6, 32, 0, [120, 90, 30], .95);
        cyl(f, 0, 0, -56, 36, 8, g, 1);
        cyl(f, 0, 0, -20, 46, 32, g, 1);
        cyl(f, 0, 0, 26, 4, 36, [255, 225, 120], 1);
        return function (ctx) {
          for (var i = 0; i < 8; i++) { var a = t * .9 + i * .785; dot(ctx, S, 420, 240, [90 * Math.cos(a), 20 + 25 * Math.sin(a * 2), 90 * Math.sin(a)], 5, "#ffe27a"); }
        };
      }, c.firstChild);
      S.cam.cy = .6;
    });
  }
  /* access denied: a red lock that shakes */
  function denied3d() {
    var hh = $("h1"); if (!hh || !/access denied/i.test(hh.textContent)) return;
    needT3(function () {
      var S = scene(hh.parentNode, 300, 190, function (f, t, S) { S.cam.yaw = Math.sin(t * 7) * .3; lockGeom(f, [220, 60, 90]); }, hh, true);
      S.cam.cy = .55;
    });
  }

  /* ================= 5 USER-FRIENDLY FEATURES ================= */
  /* F1: "How it works" guide on the home page (role aware, can be closed) */
  function guide() {
    var hero = $(".hero"); if (!hero || !$("#cube") || LS.g("guide_off", false)) return;
    var nav = ($(".top nav") || {}).textContent || "", guest = !$(".top .right form"), steps;
    if (guest) steps = ["Create an account or log in", "Pick a session you like", "Show your 45-second code", "You are checked in"];
    else if (/Check-in/.test(nav)) steps = ["Open Check-in", "Choose the session", "Type the 8-letter code or pick the person", "Watch the Dashboard update"];
    else steps = ["Open Sessions and join one", "Open My pass before the event", "Show the code or QR to a volunteer", "Get your certificate"];
    var p = h("div", { "class": "panel" }, "<b>How it works</b><div class='steps'>" + steps.map(function (s, i) { return "<div><b>" + (i + 1) + "</b>" + s + "</div>"; }).join("") + "</div>");
    p.appendChild(btn("Got it", function () { LS.s("guide_off", true); p.remove(); }));
    hero.parentNode.insertBefore(p, hero.nextSibling);
  }
  /* F2: a plain-language legend under every 3D view */
  function legends() {
    function hint(c) {
      if (c.closest(".cert")) return "Trophy: you completed this session.";
      if (/^\/register/.test(P)) return "Orbit dots turn green as your password gets stronger. Drag to rotate.";
      if (/^\/login/.test(P) || $("h1") && /access denied/i.test($("h1").textContent)) return "Lock colour shows password progress. Red lock = no access.";
      if (/^\/my-pass/.test(P)) return "The ring shows seconds left before your code changes. Green cubes = sessions you attended.";
      if (/^\/check-in/.test(P)) return "Each green cube is one accepted check-in. The middle column pulses on every scan.";
      if (/^\/organizer/.test(P)) return "Glass tank = seats, blue = registered, green = checked in.";
      if (/^\/profile/.test(P)) return "Blue tower = sessions joined, green tower = attended.";
      if (/^\/sessions\/./.test(P)) return "Blue dots = taken seats, grey dots = free seats. Drag to rotate.";
      if (/^\/sessions/.test(P)) return "Green = plenty of seats, amber = filling up, red = full. Drag to rotate.";
      return "Drag to rotate, scroll or pinch to zoom.";
    }
    var n = 0, t = setInterval(function () {
      $$(".p3d").forEach(function (c) {
        if (c.nextElementSibling && c.nextElementSibling.classList.contains("legend")) return;
        c.parentNode.insertBefore(h("p", { "class": "legend" }, hint(c)), c.nextSibling);
      });
      if (++n > 14) clearInterval(t);
    }, 700);
  }
  /* F3: Tamil / English switch */
  function tamil() {
    var TA = {
      "Sessions": "அமர்வுகள்", "My pass": "என் பாஸ்", "Dashboard": "டாஷ்போர்டு", "Check-in": "செக்-இன்", "Organizer": "ஒருங்கிணைப்பாளர்",
      "Audit log": "தணிக்கைப் பதிவு", "Theme": "தீம்", "Log out": "வெளியேறு", "Log in": "உள்நுழை", "Register": "பதிவு செய்",
      "Live Workshop Check-In": "நேரடி பயிலரங்கு செக்-இன்", "Open my pass": "என் பாஸைத் திற", "Leave session": "அமர்விலிருந்து வெளியேறு",
      "Join session": "அமர்வில் சேர்", "Copy link": "இணைப்பை நகலெடு", "Share link": "இணைப்பைப் பகிர்", "Share": "பகிர்",
      "Filter": "வடிகட்டு", "Access denied": "அணுகல் மறுக்கப்பட்டது", "Go to home": "முகப்புக்குச் செல்", "Show password": "கடவுச்சொல்லைக் காட்டு",
      "Hide password": "கடவுச்சொல்லை மறை", "Copy code": "குறியீட்டை நகலெடு", "Full screen": "முழுத்திரை", "Save as image": "படமாகச் சேமி",
      "Check in": "செக்-இன் செய்", "Export CSV": "CSV ஏற்று", "Clear history": "வரலாற்றை அழி", "Got it": "புரிந்தது", "How it works": "எப்படி வேலை செய்கிறது",
      "Live 3D dashboard": "நேரடி 3D டாஷ்போர்டு", "Checked in": "செக்-இன் ஆனவர்கள்", "Registered": "பதிவு செய்தவர்கள்", "Seats left": "மீதமுள்ள இருக்கைகள்",
      "Waiting": "காத்திருப்போர்", "Attendance": "வருகை", "Live activity": "நேரடி செயல்பாடு", "Certificate": "சான்றிதழ்", "Add to calendar": "நாள்காட்டியில் சேர்"
    };
    var on = LS.g("ta", false), timer = null, tg;
    function apply() {
      var w = D.createTreeWalker(D.body, NodeFilter.SHOW_TEXT, null), n;
      while ((n = w.nextNode())) {
        var p = n.parentNode; if (!p || /^(SCRIPT|STYLE|TEXTAREA)$/.test(p.nodeName)) continue;
        var raw = n.nodeValue, key = raw.trim();
        if (on) { if (TA[key] && n.__en === undefined) { n.__en = raw; n.nodeValue = raw.replace(key, TA[key]); } }
        else if (n.__en !== undefined) { n.nodeValue = n.__en; n.__en = undefined; }
      }
      D.documentElement.lang = on ? "ta" : "en";
      if (tg) tg.textContent = on ? "EN" : "\u0BA4\u0BAE\u0BBF\u0BB4\u0BCD";
    }
    function run() { clearInterval(timer); apply(); if (on) timer = setInterval(apply, 1200); }
    tg = btn("\u0BA4\u0BAE\u0BBF\u0BB4\u0BCD", function () { on = !on; LS.s("ta", on); run(); });
    var r = $(".top .right"); if (r) r.insertBefore(tg, r.firstChild);
    run();
  }
  /* F4: "Starts in 2h 15m" badge on every session date */
  function countdown() {
    var M = { Jan: 0, Feb: 1, Mar: 2, Apr: 3, May: 4, Jun: 5, Jul: 6, Aug: 7, Sep: 8, Oct: 9, Nov: 10, Dec: 11 };
    var re = /(\d{1,2}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) (\d{4}), (\d{1,2}):(\d{2})/, items = [];
    $$("main p").forEach(function (p) {
      if (p.children.length) return;
      var m = re.exec(p.textContent); if (!m) return;
      var b = h("span", { "class": "cd" }); p.parentNode.insertBefore(b, p.nextSibling);
      items.push({ b: b, d: new Date(+m[3], M[m[2]], +m[1], +m[4], +m[5]) });
    });
    if (!items.length) return;
    function tick() {
      items.forEach(function (o) {
        var ms = o.d - Date.now();
        if (ms > 0) {
          var m = Math.round(ms / 6e4), dd = Math.floor(m / 1440), hh = Math.floor(m % 1440 / 60), mm = m % 60;
          o.b.textContent = "Starts in " + (dd ? dd + "d " : "") + (hh ? hh + "h " : "") + (dd ? "" : mm + "m");
          o.b.className = "cd" + (ms < 36e5 ? " soon" : "");
        } else if (ms > -3 * 36e5) { o.b.textContent = "Started"; o.b.className = "cd soon"; }
        else { o.b.textContent = "Ended"; o.b.className = "cd end"; }
      });
    }
    tick(); setInterval(tick, 60000);
  }
  /* F5: floating Help (?) and Back-to-top buttons */
  function help() {
    var nav = ($(".top nav") || {}).textContent || "", fab = h("div", { "class": "fab" });
    var up = btn("\u2191", function () { window.scrollTo({ top: 0, behavior: "smooth" }); }, ""); up.title = "Back to top"; up.style.display = "none";
    var q = btn("?", function () {
      var tips = ["3D views: drag to rotate, scroll or pinch to zoom.", "Theme button switches light and dark mode.", "Share link copies a clean link to this page."];
      if (/My pass/.test(nav)) tips.unshift("Join a session, then open My pass and show the code to a volunteer. The code changes every 45 seconds.");
      if (/Check-in/.test(nav)) tips.unshift("Check-in: type the 8-letter code, or search a name and tap Check in. Dashboard shows the live count.");
      if (/Organizer/.test(nav)) tips.unshift("Organizer: create sessions, post announcements, and revoke codes if needed.");
      if (/^\/sessions/.test(P)) tips.push("Press / on this page to search quickly. Tap the star to save a favourite.");
      var m = h("div", { "class": "modal" }, "<div class='box'><h2>Quick help</h2><ul>" + tips.map(function (t) { return "<li>" + t + "</li>"; }).join("") + "</ul></div>");
      m.querySelector(".box").appendChild(btn("Close", function () { m.remove(); }, "btn"));
      m.onclick = function (e) { if (e.target === m) m.remove(); };
      D.body.appendChild(m);
    }, ""); q.title = "Help";
    fab.appendChild(up); fab.appendChild(q); D.body.appendChild(fab);
    addEventListener("scroll", function () { up.style.display = window.scrollY > 400 ? "" : "none"; }, { passive: true });
    D.addEventListener("keydown", function (e) { if (e.key === "Escape") { var m = $(".modal"); if (m) m.remove(); } });
  }

  function go() {
    var redirected = false;
    safe("urlGuard", function () { redirected = urlGuard(); });
    if (redirected) return;
    safe("sessionsUrl", sessionsUrl); safe("shareBtn", shareBtn);
    safe("login3d", login3d); safe("profile3d", profile3d); safe("audit3d", audit3d); safe("cert3d", cert3d); safe("denied3d", denied3d);
    safe("guide", guide); safe("legends", legends); safe("tamil", tamil); safe("countdown", countdown); safe("help", help);
    D.documentElement.setAttribute("data-plus", "4");
    console.log("EventSync plus.js v4 extras loaded on " + P);
  }
  if (D.readyState === "loading") D.addEventListener("DOMContentLoaded", go); else go();
})();

/* =====================================================================================
   PART C (v5): neat URLs, breadcrumbs, home 3D, and many more features
   ===================================================================================== */
(function () {
  var X = window.ESX; if (!X) return;
  var $ = X.$, $$ = X.$$, h = X.h, btn = X.btn, LS = X.LS, toast = X.toast, safe = X.safe;
  var D = document, P = location.pathname;
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  var MON = { Jan: 0, Feb: 1, Mar: 2, Apr: 3, May: 4, Jun: 5, Jul: 6, Aug: 7, Sep: 8, Oct: 9, Nov: 10, Dec: 11 };
  var DATE_RE = /(\d{1,2}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) (\d{4}), (\d{1,2}):(\d{2})/;

  D.head.appendChild(h("style", {},
    ".prog{position:fixed;top:0;left:0;height:3px;width:0;background:linear-gradient(90deg,var(--a),var(--b));z-index:120}" +
    ".crumbs{font-size:13px;color:var(--muted);margin:0 0 10px}.crumbs a{text-decoration:none}" +
    "th{cursor:pointer}th.asc:after{content:' \\25B2'}th.desc:after{content:' \\25BC'}" +
    "html.big body{zoom:1.12}html.huge body{zoom:1.25}" +
    ".recent{margin:6px 0;font-size:13px}.recent a{display:inline-block;margin:2px 6px 2px 0;padding:4px 10px;border-radius:14px;background:var(--line);text-decoration:none;color:var(--ink)}" +
    ".conf{position:fixed;inset:0;pointer-events:none;z-index:110}" +
    ".ver{display:inline-block;margin-left:8px;padding:2px 8px;border-radius:10px;background:var(--line);font-size:11px}" +
    ".hello{font-size:18px;margin:0 0 4px}" +
    "@media print{.prog,.crumbs{display:none}}"));

  /* 1. neat URL: no double or trailing slash, no empty params, sorted params, canonical link */
  function tidyUrl() {
    var u = new URL(location.href), ch = false;
    var path = u.pathname.replace(/\/{2,}/g, "/"); if (path.length > 1) path = path.replace(/\/$/, "");
    if (path !== u.pathname) { u.pathname = path; ch = true; }
    var ent = []; u.searchParams.forEach(function (v, k) { if (v !== "") ent.push([k, v]); else ch = true; });
    var sorted = ent.slice().sort(function (a, b) { return a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0; });
    if (JSON.stringify(sorted) !== JSON.stringify(ent)) ch = true;
    if (location.hash === "#") ch = true;
    if (ch) {
      u.search = ""; sorted.forEach(function (e) { u.searchParams.append(e[0], e[1]); });
      history.replaceState(null, "", u.pathname + u.search + (location.hash === "#" ? "" : u.hash));
    }
    if (!$('link[rel="canonical"]')) D.head.appendChild(h("link", { rel: "canonical", href: location.origin + u.pathname }));
  }
  /* 2. breadcrumbs: Home > Sessions > Flask Basics */
  function crumbs() {
    var segs = P.split("/").filter(Boolean), main = $("main"); if (!segs.length || !main) return;
    var known = ["/sessions", "/organizer", "/my-pass", "/check-in", "/dashboard", "/profile", "/register", "/login"];
    var L = { "my-pass": "My pass", "check-in": "Check-in" }, out = ['<a href="/">Home</a>'], acc = "";
    segs.forEach(function (s, i) {
      acc += "/" + s;
      var last = i === segs.length - 1, idLike = i > 0 && (s.length > 14 || /\d/.test(s));
      var label = L[s] || (idLike ? (($("h1") || {}).textContent || s).trim() : s.charAt(0).toUpperCase() + s.slice(1).replace(/-/g, " "));
      out.push(!last && known.indexOf(acc) > -1 ? '<a href="' + acc + '">' + esc(label) + "</a>" : "<span>" + esc(label) + "</span>");
    });
    main.insertBefore(h("div", { "class": "crumbs" }, out.join(" \u203A ")), main.firstChild);
  }
  /* 3. reading progress bar */
  function scrollBar() {
    var b = h("div", { "class": "prog" }); D.body.appendChild(b);
    function u() { var m = D.documentElement.scrollHeight - innerHeight; b.style.width = (m > 0 ? scrollY / m * 100 : 0) + "%"; }
    addEventListener("scroll", u, { passive: true }); u();
  }
  /* 4. recently viewed sessions */
  function recent() {
    var list = LS.g("recent", []);
    if (/^\/sessions\/./.test(P)) {
      var t = (($("h1") || {}).textContent || "").trim(); if (!t) return;
      list = list.filter(function (x) { return x.u !== P; }); list.unshift({ t: t, u: P }); LS.s("recent", list.slice(0, 5));
    } else if (P.replace(/\/$/, "") === "/sessions" && list.length) {
      var box = $(".cards"); if (!box) return;
      box.parentNode.insertBefore(h("div", { "class": "recent" }, "Recently viewed: " + list.map(function (x) { return '<a href="' + esc(x.u) + '">' + esc(x.t) + "</a>"; }).join("")), box);
    }
  }
  /* 5. add the session to the phone calendar (.ics) */
  function ics() {
    if (!/^\/sessions\/./.test(P)) return;
    var p = $$("main p").filter(function (x) { return DATE_RE.test(x.textContent); })[0]; if (!p) return;
    var m = DATE_RE.exec(p.textContent), d = new Date(+m[3], MON[m[2]], +m[1], +m[4], +m[5]), e = new Date(d.getTime() + 36e5);
    var title = (($("h1") || {}).textContent || "EventSync session").trim();
    function z(n) { return (n < 10 ? "0" : "") + n; }
    function f(x) { return x.getFullYear() + z(x.getMonth() + 1) + z(x.getDate()) + "T" + z(x.getHours()) + z(x.getMinutes()) + "00"; }
    var host = $("section.panel.narrow .row") || $("section.panel.narrow"); if (!host) return;
    host.appendChild(btn("Add to calendar (.ics)", function () {
      var body = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//EventSync//EN", "BEGIN:VEVENT", "UID:" + Date.now() + "@eventsync",
        "DTSTAMP:" + new Date().toISOString().replace(/[-:]|\.\d{3}/g, ""), "DTSTART:" + f(d), "DTEND:" + f(e), "SUMMARY:" + title.replace(/[,;]/g, " "), "END:VEVENT", "END:VCALENDAR"].join("\r\n");
      var a = h("a", { download: "session.ics", href: URL.createObjectURL(new Blob([body], { type: "text/calendar" })) }); a.click();
    }));
  }
  /* 6. seats warning on the session page */
  function seatsWarn() {
    var pn = $("section.panel.narrow"), pr = $("progress"); if (!pn || !pr || !/^\/sessions\/./.test(P)) return;
    var left = +pr.max - +pr.value, msg = left <= 0 ? "This session is full - new people may go to the waiting list." : left <= 3 ? "Hurry! Only " + left + " seat" + (left > 1 ? "s" : "") + " left." : "";
    if (msg) pn.insertBefore(h("div", { "class": "flash warn" }, msg), pn.firstChild);
  }
  /* 7. text size (Aa) and Lite 3D buttons in the floating menu */
  function fabExtras() {
    var fab = $(".fab"); if (!fab) { fab = h("div", { "class": "fab" }); D.body.appendChild(fab); }
    var sz = LS.g("size", 0), root = D.documentElement;
    function setSz() { root.classList.toggle("big", sz === 1); root.classList.toggle("huge", sz === 2); }
    setSz();
    var a = btn("Aa", function () { sz = (sz + 1) % 3; LS.s("size", sz); setSz(); toast(["Normal text", "Bigger text", "Biggest text"][sz]); }, ""); a.title = "Text size";
    var l = btn("\u26A1", function () { window.PLUS_LITE = !window.PLUS_LITE; LS.s("lite", window.PLUS_LITE); toast(window.PLUS_LITE ? "Lite 3D on (saves battery)" : "Full 3D on"); }, ""); l.title = "Lite 3D mode";
    fab.insertBefore(l, fab.firstChild); fab.insertBefore(a, fab.firstChild);
  }
  /* 8. live seat numbers on the Sessions page (refresh every 25 s) */
  function liveSeats() {
    if (P.replace(/\/$/, "") !== "/sessions") return;
    setInterval(function () {
      if (D.hidden || !navigator.onLine) return;
      fetch("/sessions", { credentials: "same-origin" }).then(function (r) { return r.text(); }).then(function (t) {
        var doc = new DOMParser().parseFromString(t, "text/html"), fresh = $$(".cards .card", doc);
        $$(".cards .card").forEach(function (c) {
          var f = fresh.filter(function (x) { return x.getAttribute("href") === c.getAttribute("href"); })[0]; if (!f) return;
          var a = $("progress", c), b = $("progress", f); if (a && b) { a.max = b.max; a.value = b.value; }
          var pa = $$("p", c), pb = $$("p", f);
          if (pa.length && pb.length) { var la = pa[pa.length - 1], lb = pb[pb.length - 1]; if (la.innerHTML !== lb.innerHTML) la.innerHTML = lb.innerHTML; }
        });
      }).catch(function () {});
    }, 25000);
  }
  /* 9. keyboard shortcuts: ? help, t theme, g then s/p/d/c/o/h to jump */
  function keys() {
    var g = 0, map = { s: "Sessions", p: "My pass", d: "Dashboard", c: "Check-in", o: "Organizer" };
    function modal() {
      var m = h("div", { "class": "modal" }, "<div class='box'><h2>Keyboard shortcuts</h2><ul><li><b>/</b> search sessions</li><li><b>t</b> switch theme</li><li><b>g</b> then <b>s</b> Sessions, <b>p</b> My pass, <b>d</b> Dashboard, <b>c</b> Check-in, <b>o</b> Organizer, <b>h</b> Home</li><li><b>?</b> this list, <b>Esc</b> close</li></ul></div>");
      m.querySelector(".box").appendChild(btn("Close", function () { m.remove(); }, "btn"));
      m.onclick = function (e) { if (e.target === m) m.remove(); };
      D.body.appendChild(m);
    }
    D.addEventListener("keydown", function (e) {
      var t = e.target, typing = /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName) || t.isContentEditable;
      if (typing || e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.key === "?") { modal(); return; }
      if (e.key === "t") { var th = $("#theme"); if (th) th.click(); return; }
      if (g && (map[e.key] || e.key === "h")) {
        g = 0;
        if (e.key === "h") { location.href = "/"; return; }
        var a = $$(".top nav a").filter(function (x) { return x.textContent.trim() === map[e.key]; })[0];
        if (a) location.href = a.getAttribute("href"); else toast("Not available for your account");
        return;
      }
      if (e.key === "g") { g = 1; setTimeout(function () { g = 0; }, 900); }
    });
  }
  /* 10. confetti when a check-in succeeds */
  function confetti() {
    if (window.PLUS_LITE) return;
    var c = h("canvas", { "class": "conf" }); c.width = innerWidth; c.height = innerHeight; D.body.appendChild(c);
    var x = c.getContext("2d"), ps = [], i, t0 = Date.now();
    for (i = 0; i < 90; i++) ps.push({ x: Math.random() * c.width, y: -20 - Math.random() * 200, vx: (Math.random() - .5) * 3, vy: 2 + Math.random() * 4, r: 3 + Math.random() * 4, col: "hsl(" + Math.floor(Math.random() * 360) + ",80%,60%)" });
    (function f() {
      x.clearRect(0, 0, c.width, c.height);
      ps.forEach(function (p) { p.x += p.vx; p.y += p.vy; p.vy += .05; x.fillStyle = p.col; x.fillRect(p.x, p.y, p.r, p.r * 1.6); });
      if (Date.now() - t0 < 2200) requestAnimationFrame(f); else c.remove();
    })();
  }
  function party() {
    var msg = $("#msg"), out = $("#result"), fired = false;
    if (msg) new MutationObserver(function () { if (!fired && /checked in/i.test(msg.textContent)) { fired = true; confetti(); } }).observe(msg, { childList: true, characterData: true, subtree: true });
    if (out) new MutationObserver(function () { if (out.classList.contains("ok") && out.textContent.trim()) confetti(); }).observe(out, { childList: true });
  }
  /* 11. friendly greeting on the home page */
  function hello() {
    var hh = $(".hero h1"), me = $(".top .right a.ghost"); if (!hh || !me || !$("#cube")) return;
    var hr = new Date().getHours(), part = hr < 12 ? "Good morning" : hr < 17 ? "Good afternoon" : "Good evening";
    hh.parentNode.insertBefore(h("p", { "class": "hello" }, part + ", " + esc(me.textContent.trim()) + "!"), hh);
  }
  /* 12. click any table heading to sort, and download any table as CSV */
  function tables() {
    D.addEventListener("click", function (e) {
      var th = e.target.closest && e.target.closest("th"); if (!th) return;
      var tb = th.closest("table"); if (!tb || !tb.tBodies[0]) return;
      var i = th.cellIndex, asc = !th.classList.contains("asc");
      $$("th", tb).forEach(function (x) { x.classList.remove("asc", "desc"); }); th.classList.add(asc ? "asc" : "desc");
      var rows = Array.prototype.slice.call(tb.tBodies[0].rows);
      rows.sort(function (a, b) {
        var x = (a.cells[i] || {}).textContent || "", y = (b.cells[i] || {}).textContent || "", nx = parseFloat(x), ny = parseFloat(y);
        var r = (!isNaN(nx) && !isNaN(ny)) ? nx - ny : x.localeCompare(y); return asc ? r : -r;
      });
      rows.forEach(function (r) { tb.tBodies[0].appendChild(r); });
    });
    function addCsv() {
      $$("main table").forEach(function (tb) {
        if (tb.__csv) return; tb.__csv = 1;
        var host = tb.closest(".tbl") || tb;
        host.parentNode.insertBefore(btn("Download CSV", function () {
          var rows = $$("tr", tb).map(function (r) { return $$("th,td", r).map(function (c) { return '"' + c.textContent.trim().replace(/"/g, '""') + '"'; }).join(","); });
          var a = h("a", { download: (D.title || "table").replace(/\W+/g, "-") + ".csv", href: URL.createObjectURL(new Blob([rows.join("\n")], { type: "text/csv" })) }); a.click();
        }), host);
      });
    }
    addCsv(); var n = 0, t = setInterval(function () { addCsv(); if (++n > 8) clearInterval(t); }, 1000);
  }
  /* 13. home page: live 3D tanks of every session (capacity vs registered) */
  function home3d() {
    var hero = $(".hero"); if (!hero || !$("#cube") || !$(".top .right form")) return;
    fetch("/sessions", { credentials: "same-origin" }).then(function (r) { return r.text(); }).then(function (t) {
      var doc = new DOMParser().parseFromString(t, "text/html"), cs = $$(".cards .card", doc); if (!cs.length) return;
      var items = cs.map(function (c) { var p = $("progress", c) || { value: 0, max: 1 }; return { a: +p.max, r: +p.value, b: 0 }; });
      X.needT3(function () {
        X.tanks(hero, items);
        hero.appendChild(h("p", { "class": "legend" }, "Live: glass tank = seats, blue = people registered, one tank per session."));
      });
    }).catch(function () {});
  }
  /* 14. warn before leaving a half-filled register form */
  function guardForm() {
    if (!/^\/register/.test(P)) return;
    var f = $("form.stack"); if (!f) return; var dirty = false;
    f.addEventListener("input", function () { dirty = true; }); f.addEventListener("submit", function () { dirty = false; });
    addEventListener("beforeunload", function (e) { if (dirty) { e.preventDefault(); e.returnValue = ""; } });
  }
  /* 15. site-wide offline banner + visible version badge (so you can see the new file is running) */
  function banner() {
    if (!$(".offline")) {
      var off = h("div", { "class": "offline hide" }, "You are offline - some features will wait for the network");
      D.body.insertBefore(off, D.body.firstChild);
      var net = function () { off.classList.toggle("hide", navigator.onLine); };
      addEventListener("online", net); addEventListener("offline", net); net();
    }
    var ft = $("footer"); if (ft) ft.appendChild(h("span", { "class": "ver" }, "plus v5 \u2713"));
  }

  function go() {
    safe("tidyUrl", tidyUrl); safe("crumbs", crumbs); safe("scrollBar", scrollBar); safe("recent", recent);
    safe("ics", ics); safe("seatsWarn", seatsWarn); safe("fabExtras", fabExtras); safe("liveSeats", liveSeats);
    safe("keys", keys); safe("party", party); safe("hello", hello); safe("tables", tables);
    safe("home3d", home3d); safe("guardForm", guardForm); safe("banner", banner);
    D.documentElement.setAttribute("data-plus", "5");
    console.log("EventSync plus.js v5 loaded on " + P);
  }
  if (D.readyState === "loading") D.addEventListener("DOMContentLoaded", go); else go();
})();

/* =====================================================================================
   PART D (v6): CHARTS & GRAPHS - donut, bar, horizontal bar and line charts (pure canvas, no library)
   Paste this block at the very END of plus.js (after Part C). It needs window.ESX from Part A.
   Pages: Sessions, Session detail, My pass, Check-in (kiosk), Dashboard, Organizer, Roster, Audit log, Profile
   ===================================================================================== */
(function () {
  var X = window.ESX; if (!X) return;
  var $ = X.$, $$ = X.$$, h = X.h, btn = X.btn, LS = X.LS, safe = X.safe;
  var D = document, P = location.pathname;
  var COL = ["#6e50ff", "#3b9bff", "#3ddc84", "#f0aa28", "#dc3c5a", "#22c1c3", "#c04bd6"];
  var GREEN = "#3ddc84", BLUE = "#3b9bff", AMBER = "#f0aa28", RED = "#dc3c5a", GREY = "#9aa0bd";
  var charts = [];

  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function cut(s, n) { s = String(s); return s.length > n ? s.slice(0, n - 1) + "\u2026" : s; }
  function tally(a) { var o = {}; a.forEach(function (k) { o[k] = (o[k] || 0) + 1; }); return o; }
  function top(o, n) { return Object.keys(o).sort(function (a, b) { return o[b] - o[a]; }).slice(0, n); }
  function niceMax(m) { return m <= 4 ? 4 : Math.ceil(m / 4) * 4; }
  function resultColor(k) { return /accept|ok|success|checked/i.test(k) ? GREEN : /dup|warn|wait/i.test(k) ? AMBER : RED; }
  function theme() {
    var cs = getComputedStyle(D.documentElement);
    function g(n, d) { return (cs.getPropertyValue(n) || "").trim() || d; }
    return { ink: g("--ink", "#172046"), muted: g("--muted", "#6b7390"), line: g("--line", "#d9ddf0") };
  }
  function rr(x, px, py, w, ht, r) {
    r = Math.min(r, w / 2, ht / 2);
    x.beginPath(); x.moveTo(px + r, py); x.arcTo(px + w, py, px + w, py + ht, r); x.arcTo(px + w, py + ht, px, py + ht, r);
    x.arcTo(px, py + ht, px, py, r); x.arcTo(px, py, px + w, py, r); x.closePath();
  }

  D.head.appendChild(h("style", {},
    ".chartgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:14px;margin:14px 0}" +
    ".chartgrid .wide{grid-column:1/-1}" +
    ".chartcard{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:14px 16px;min-width:0}" +
    ".chartcard h3{margin:0 0 8px;font-size:16px}.chartcard canvas{display:block;max-width:100%}" +
    ".clegend{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:12px;color:var(--muted);margin-top:6px}" +
    ".clegend i{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:5px}" +
    ".charts-off .chartgrid{display:none}@media print{.chartgrid{break-inside:avoid}}"));

  /* ---------- chart card factory ---------- */
  function grid(host, before) {
    var g = h("div", { "class": "chartgrid" });
    if (before) host.insertBefore(g, before); else host.appendChild(g);
    return g;
  }
  function mk(title, host, height, drawFn, wide) {
    var box = h("div", { "class": "chartcard" + (wide ? " wide" : "") }), c = h("canvas"), lg = h("div", { "class": "clegend" });
    box.appendChild(h("h3", {}, esc(title))); box.appendChild(c); box.appendChild(lg);
    var row = h("div", { "class": "row" });
    row.appendChild(btn("Save PNG", function () {
      var t = h("canvas", { width: c.width, height: c.height }), tx = t.getContext("2d");
      tx.fillStyle = getComputedStyle(box).backgroundColor || "#fff"; tx.fillRect(0, 0, t.width, t.height); tx.drawImage(c, 0, 0);
      h("a", { download: title.replace(/\W+/g, "-") + ".png", href: t.toDataURL("image/png") }).click();
    }));
    box.appendChild(row); host.appendChild(box);
    var o = {
      box: box, c: c, H: height, draw: drawFn, data: null, sig: "", raf: 0,
      set: function (d, legend, ht) {
        var s = JSON.stringify([d, ht]); if (s === o.sig) return; o.sig = s;
        o.data = d; if (ht) o.H = ht;
        lg.innerHTML = (legend || []).map(function (i) { return "<span><i style='background:" + i.c + "'></i>" + esc(i.l) + (i.v != null ? " " + i.v : "") + "</span>"; }).join("");
        o.render(true);
      },
      render: function (anim) {
        var w = Math.max(240, Math.floor((box.clientWidth || 300) - 32)), ht = o.H, r = window.devicePixelRatio || 1, T = theme();
        c.width = w * r; c.height = ht * r; c.style.width = w + "px"; c.style.height = ht + "px";
        var x = c.getContext("2d"), t0 = Date.now(), dur = anim && !window.PLUS_LITE ? 600 : 0;
        cancelAnimationFrame(o.raf);
        (function f() {
          var p = dur ? Math.min(1, (Date.now() - t0) / dur) : 1; p = 1 - Math.pow(1 - p, 3);
          x.setTransform(r, 0, 0, r, 0, 0); x.clearRect(0, 0, w, ht);
          try { o.draw(x, w, ht, T, p, o.data || {}); } catch (e) { console.error("plus.js [chart]", e); return; }
          if (p < 1) o.raf = requestAnimationFrame(f);
        })();
      }
    };
    charts.push(o); return o;
  }
  function live(fn, ms) { fn(); setInterval(function () { if (!D.hidden) safe("chart-live", fn); }, ms || 5000); }
  function noData(x, w, ht, T) { x.fillStyle = T.muted; x.textAlign = "center"; x.textBaseline = "middle"; x.font = "14px sans-serif"; x.fillText("No data yet", w / 2, ht / 2); x.textBaseline = "alphabetic"; }
  function grid4(x, T, L, Tp, pw, ph, mx) {
    x.font = "11px sans-serif"; x.textBaseline = "middle"; x.lineWidth = 1;
    for (var g = 0; g <= 4; g++) {
      var y = Tp + ph - ph * g / 4;
      x.strokeStyle = T.line; x.beginPath(); x.moveTo(L, y); x.lineTo(L + pw, y); x.stroke();
      x.fillStyle = T.muted; x.textAlign = "right"; x.fillText(Math.round(mx * g / 4), L - 5, y);
    }
  }

  /* ---------- 4 chart painters ---------- */
  /* donut: d = { parts:[{l,v,c}], center:"text", sub:"text" } */
  function dDonut(x, w, ht, T, p, d) {
    var tot = 0; (d.parts || []).forEach(function (s) { tot += s.v; });
    if (!tot) return noData(x, w, ht, T);
    var cx = w / 2, cy = ht / 2, R = Math.min(w, ht) / 2 - 8, r0 = R * .62, a = -Math.PI / 2;
    d.parts.forEach(function (s) {
      var sw = s.v / tot * Math.PI * 2 * p;
      if (s.v > 0) { x.beginPath(); x.arc(cx, cy, R, a, a + sw); x.arc(cx, cy, r0, a + sw, a, true); x.closePath(); x.fillStyle = s.c; x.fill(); }
      a += sw;
    });
    x.fillStyle = T.ink; x.textAlign = "center"; x.textBaseline = "middle"; x.font = "bold 24px sans-serif";
    x.fillText(d.center != null ? d.center : tot, cx, cy - (d.sub ? 6 : 0));
    if (d.sub) { x.fillStyle = T.muted; x.font = "12px sans-serif"; x.fillText(d.sub, cx, cy + 16); }
    x.textBaseline = "alphabetic";
  }
  /* horizontal bars: d = { rows:[{l,v,max,c,txt}] } */
  function dHbars(x, w, ht, T, p, d) {
    var rows = d.rows || []; if (!rows.length) return noData(x, w, ht, T);
    var padL = Math.min(120, w * .34), bw = w - padL - 64;
    x.font = "12px sans-serif"; x.textBaseline = "middle";
    rows.forEach(function (s, i) {
      var y = 8 + i * 30, f = Math.min(1, s.v / (s.max || 1)) * p;
      x.fillStyle = T.muted; x.textAlign = "right"; x.fillText(cut(s.l, 16), padL - 8, y + 10);
      x.fillStyle = T.line; rr(x, padL, y + 2, bw, 16, 8); x.fill();
      if (f > 0) { x.fillStyle = s.c || COL[i % COL.length]; rr(x, padL, y + 2, Math.max(10, bw * f), 16, 8); x.fill(); }
      x.fillStyle = T.ink; x.textAlign = "left"; x.fillText(s.txt != null ? s.txt : s.v, padL + bw + 8, y + 10);
    });
    x.textBaseline = "alphabetic";
  }
  /* grouped vertical bars: d = { labels:[], series:[{n,c,v:[]}] } */
  function dBars(x, w, ht, T, p, d) {
    var labels = d.labels || [], S = d.series || []; if (!labels.length) return noData(x, w, ht, T);
    var L = 34, B = 34, Tp = 14, R = 8, pw = w - L - R, ph = ht - B - Tp, n = labels.length, ns = S.length, mx = 1;
    S.forEach(function (s) { s.v.forEach(function (v) { if (v > mx) mx = v; }); }); mx = niceMax(mx);
    grid4(x, T, L, Tp, pw, ph, mx);
    var gw = pw / n, bw = Math.min(30, gw * .8 / ns);
    labels.forEach(function (lb, i) {
      var gx = L + gw * i + gw / 2 - bw * ns / 2;
      S.forEach(function (s, k) {
        var v = s.v[i] || 0, bh = v / mx * ph * p;
        if (bh > .5) { x.fillStyle = s.c; rr(x, gx + k * bw + 1, Tp + ph - bh, bw - 2, bh, 3); x.fill(); }
        if (v && bw >= 14 && p === 1) { x.fillStyle = T.ink; x.textAlign = "center"; x.textBaseline = "middle"; x.fillText(v, gx + k * bw + bw / 2, Tp + ph - bh - 8); }
      });
      x.fillStyle = T.muted; x.textAlign = "center"; x.textBaseline = "top"; x.fillText(cut(lb, n > 6 ? 6 : 10), L + gw * i + gw / 2, Tp + ph + 6);
    });
    x.textBaseline = "alphabetic";
  }
  /* area line: d = { labels:[], vals:[], c:"#hex" } */
  function dLine(x, w, ht, T, p, d) {
    var vals = d.vals || [], labels = d.labels || [], n = vals.length; if (!n) return noData(x, w, ht, T);
    var L = 34, B = 30, Tp = 14, R = 14, pw = w - L - R, ph = ht - B - Tp, mx = niceMax(Math.max.apply(null, vals.concat(1)));
    grid4(x, T, L, Tp, pw, ph, mx);
    var pts = vals.map(function (v, i) { return [L + (n > 1 ? pw * i / (n - 1) : pw / 2), Tp + ph - v / mx * ph * p]; }), col = d.c || COL[0];
    x.beginPath(); x.moveTo(pts[0][0], Tp + ph); pts.forEach(function (q) { x.lineTo(q[0], q[1]); }); x.lineTo(pts[n - 1][0], Tp + ph); x.closePath();
    x.globalAlpha = .18; x.fillStyle = col; x.fill(); x.globalAlpha = 1;
    x.beginPath(); pts.forEach(function (q, i) { if (i) x.lineTo(q[0], q[1]); else x.moveTo(q[0], q[1]); });
    x.strokeStyle = col; x.lineWidth = 2.5; x.lineJoin = "round"; x.stroke();
    pts.forEach(function (q) { x.beginPath(); x.arc(q[0], q[1], 3.5, 0, 6.2832); x.fillStyle = col; x.fill(); });
    var step = Math.ceil(n / 6); x.fillStyle = T.muted; x.textAlign = "center"; x.textBaseline = "top"; x.font = "11px sans-serif";
    pts.forEach(function (q, i) { if (i % step === 0 || i === n - 1) x.fillText(labels[i] || "", q[0], Tp + ph + 8); });
    x.textBaseline = "alphabetic";
  }

  /* =============== 1. SESSIONS LIST =============== */
  function sessionsCh() {
    if (P.replace(/\/$/, "") !== "/sessions") return;
    var box = $(".cards"); if (!box || !$$(".cards .card").length) return;
    var g = grid(box.parentNode, box.nextSibling);
    var a = mk("Seats overview", g, 230, dDonut), b = mk("How full is each session", g, 200, dHbars);
    live(function () {
      var d = $$(".cards .card").map(function (c) { var pr = $("progress", c); return { t: (($("h3", c) || {}).textContent || "").trim(), v: pr ? +pr.value : 0, m: pr ? +pr.max : 0 }; });
      var tk = 0, tot = 0; d.forEach(function (s) { tk += s.v; tot += s.m; });
      a.set({ parts: [{ l: "Taken", v: tk, c: BLUE }, { l: "Free", v: Math.max(0, tot - tk), c: GREY }], center: tot ? Math.round(tk / tot * 100) + "%" : "0%", sub: "filled" },
        [{ l: "Taken", c: BLUE, v: tk }, { l: "Free", c: GREY, v: Math.max(0, tot - tk) }]);
      b.set({ rows: d.map(function (s) { var pc = s.m ? s.v / s.m : 0; return { l: s.t, v: s.v, max: s.m, txt: s.v + "/" + s.m, c: pc >= 1 ? RED : pc > .7 ? AMBER : GREEN }; }) },
        [{ l: "Plenty", c: GREEN }, { l: "Filling up", c: AMBER }, { l: "Full", c: RED }], Math.max(60, d.length * 30 + 16));
    }, 6000);
  }

  /* =============== 2. SESSION DETAIL =============== */
  function detailCh() {
    var pn = $("section.panel.narrow"), pr = $("progress"); if (!pn || !pr || !/^\/sessions\/./.test(P)) return;
    var g = grid(pn, null), a = mk("Seats", g, 220, dDonut, true);
    live(function () {
      var m = +pr.max, v = +pr.value;
      a.set({ parts: [{ l: "Taken", v: v, c: BLUE }, { l: "Free", v: Math.max(0, m - v), c: GREY }], center: v + "/" + m, sub: "seats taken" },
        [{ l: "Taken", c: BLUE, v: v }, { l: "Free", c: GREY, v: Math.max(0, m - v) }]);
    }, 8000);
  }

  /* =============== 3. MY PASS (list of my sessions) =============== */
  function myPassCh() {
    if (!/^\/my-pass/.test(P) || $("#pass")) return;
    var cards = $$(".cards .card"), box = $(".cards"); if (!cards.length || !box) return;
    var cnt = tally(cards.map(function (c) { return (($("b", c) || {}).textContent || "").trim().toLowerCase(); }));
    var g = grid(box.parentNode, box.nextSibling), a = mk("My sessions by status", g, 230, dDonut, true);
    var parts = [{ l: "Registered", v: cnt["registered"] || 0, c: BLUE }, { l: "Checked in", v: cnt["checked in"] || 0, c: GREEN }, { l: "Waitlisted", v: cnt["waitlisted"] || 0, c: AMBER }];
    a.set({ parts: parts, center: Math.round((cnt["checked in"] || 0) / cards.length * 100) + "%", sub: "attended" }, parts.map(function (s) { return { l: s.l, c: s.c, v: s.v }; }));
  }

  /* =============== 4. CHECK-IN KIOSK =============== */
  function kioskCh() {
    var f = $("#kiosk"); if (!f) return;
    var g = grid(f.parentNode, null), a = mk("Scan results", g, 220, dDonut), b = mk("Accepted check-ins per minute", g, 220, dLine);
    live(function () {
      var hist = LS.g("ks_hist", []), c = { ok: 0, warn: 0, bad: 0 };
      hist.forEach(function (s) { c[s.c] = (c[s.c] || 0) + 1; });
      var parts = [{ l: "Accepted", v: c.ok, c: GREEN }, { l: "Duplicate", v: c.warn, c: AMBER }, { l: "Rejected", v: c.bad, c: RED }];
      a.set({ parts: parts, center: hist.length, sub: "scans" }, parts.map(function (s) { return { l: s.l, c: s.c, v: s.v }; }));
      var keys = [], map = {};
      hist.forEach(function (s) {
        if (s.c !== "ok") return;
        var m = /(\d{1,2}):(\d{2}):\d{2}\s*(AM|PM)?/i.exec(s.t || ""); if (!m) return;
        var k = m[1] + ":" + m[2] + (m[3] ? " " + m[3].toUpperCase() : ""); if (!map[k]) { map[k] = 0; keys.push(k); } map[k]++;
      });
      keys = keys.slice(-12);
      b.set({ labels: keys, vals: keys.map(function (k) { return map[k]; }), c: GREEN }, [{ l: "Accepted per minute (last 12 minutes)", c: GREEN }]);
    }, 2500);
  }

  /* =============== 5. DASHBOARD (parses the live activity list) =============== */
  var ACT = /(\d{1,2}:\d{2}:\d{2})\s+(\S+)\s+-\s+(\w+)\s+\((.+?)\)\s*:\s*(\w+)/;
  function dashCh() {
    if (!/^\/dashboard/.test(P)) return;
    var main = $("main"); if (!main) return;
    var hd = $$("h1,h2,h3", main).filter(function (e) { return /live activity/i.test(e.textContent); })[0];
    var anchor = hd ? (hd.closest(".panel") || hd.parentNode) : null;
    var g = anchor && anchor.parentNode ? grid(anchor.parentNode, anchor) : grid(main, null);
    var a = mk("Results", g, 230, dDonut), b = mk("Actions", g, 230, dBars), c = mk("Busiest sessions", g, 200, dHbars), l = mk("Activity timeline (per minute)", g, 220, dLine, true);
    live(function () {
      var ev = [];
      $$("li,tr", main).forEach(function (e) { var m = ACT.exec(e.textContent.replace(/\s+/g, " ")); if (m) ev.push({ t: m[1], a: m[2], act: m[3], s: m[4], r: m[5].toLowerCase() }); });
      var rs = tally(ev.map(function (e) { return e.r; })), rk = top(rs, 5);
      a.set({ parts: rk.map(function (k) { return { l: k, v: rs[k], c: resultColor(k) }; }), center: ev.length, sub: "events" }, rk.map(function (k) { return { l: k, c: resultColor(k), v: rs[k] }; }));
      var ac = tally(ev.map(function (e) { return e.act; })), ak = top(ac, 7);
      b.set({ labels: ak, series: [{ n: "Events", c: COL[0], v: ak.map(function (k) { return ac[k]; }) }] }, [{ l: "Events per action", c: COL[0] }]);
      var sc = tally(ev.map(function (e) { return e.s; })), sk = top(sc, 6), mx = sk.length ? sc[sk[0]] : 1;
      c.set({ rows: sk.map(function (k, i) { return { l: k, v: sc[k], max: mx, c: COL[i % COL.length] }; }) }, [], Math.max(60, sk.length * 30 + 16));
      var tc = tally(ev.map(function (e) { return e.t.slice(0, e.t.length - 3); })), tk = Object.keys(tc).sort().slice(-12);
      l.set({ labels: tk, vals: tk.map(function (k) { return tc[k]; }), c: COL[1] }, [{ l: "Events per minute", c: COL[1] }]);
    }, 4000);
  }

  /* =============== 6. ORGANIZER OVERVIEW =============== */
  function organizerCh() {
    if (!$('input[name="capacity"]') || !$('input[name="starts_at"]')) return;
    var cards = $$(".cards .card"), box = $(".cards"); if (!cards.length || !box) return;
    var labels = [], seats = [], reg = [], inn = [];
    cards.forEach(function (c) {
      var m = /(\d+) in \/ (\d+) registered \/ (\d+) seats/.exec(c.textContent); if (!m) return;
      labels.push((($("h3", c) || {}).textContent || "").trim()); inn.push(+m[1]); reg.push(+m[2]); seats.push(+m[3]);
    });
    if (!labels.length) return;
    var g = grid(box.parentNode, box.nextSibling), a = mk("Seats, registered and checked in", g, 260, dBars, true);
    a.set({ labels: labels, series: [{ n: "Seats", c: GREY, v: seats }, { n: "Registered", c: BLUE, v: reg }, { n: "Checked in", c: GREEN, v: inn }] },
      [{ l: "Seats", c: GREY }, { l: "Registered", c: BLUE }, { l: "Checked in", c: GREEN }]);
    var sum = function (r) { return r.reduce(function (s, v) { return s + v; }, 0); }, R = sum(reg), I = sum(inn);
    var d = mk("Overall attendance", g, 220, dDonut);
    d.set({ parts: [{ l: "Checked in", v: I, c: GREEN }, { l: "Not yet", v: Math.max(0, R - I), c: BLUE }], center: R ? Math.round(I / R * 100) + "%" : "0%", sub: "of registered" },
      [{ l: "Checked in", c: GREEN, v: I }, { l: "Not yet", c: BLUE, v: Math.max(0, R - I) }]);
  }

  /* =============== 7. ROSTER (one session) =============== */
  function rosterCh() {
    var tb = $("table"); if (!tb || !/^\/organizer\/sessions\/./.test(P)) return;
    var host = tb.closest(".tbl") || tb, g = grid(host.parentNode, host);
    var a = mk("Attendance", g, 230, dDonut), b = mk("Check-ins over time (cumulative)", g, 230, dLine);
    live(function () {
      var rows = $$("tbody tr", tb); if (!rows.length) rows = $$("tr", tb).slice(1);
      var tot = rows.length, times = [], inn = 0;
      rows.forEach(function (r) {
        var c = r.cells[4]; if (!c || r.cells.length < 5) return;
        var tx = c.textContent.trim(); if (!tx || tx === "-") return; inn++;
        var m = /(\d{1,2}):(\d{2})(?::\d{2})?\s*(AM|PM)?/i.exec(tx); if (m) times.push({ k: (+m[1]) * 60 + (+m[2]) + (/PM/i.test(m[3] || "") && +m[1] < 12 ? 720 : 0), l: m[1] + ":" + m[2] });
      });
      a.set({ parts: [{ l: "Checked in", v: inn, c: GREEN }, { l: "Not yet", v: Math.max(0, tot - inn), c: BLUE }], center: tot ? Math.round(inn / tot * 100) + "%" : "0%", sub: inn + " of " + tot },
        [{ l: "Checked in", c: GREEN, v: inn }, { l: "Not yet", c: BLUE, v: Math.max(0, tot - inn) }]);
      times.sort(function (p, q) { return p.k - q.k; });
      var lab = [], val = [], cum = 0;
      times.forEach(function (t) { cum++; if (lab.length && lab[lab.length - 1] === t.l) val[val.length - 1] = cum; else { lab.push(t.l); val.push(cum); } });
      b.set({ labels: lab, vals: val, c: GREEN }, [{ l: "People checked in so far", c: GREEN }]);
    }, 8000);
  }

  /* =============== 8. AUDIT LOG =============== */
  function auditCh() {
    var tb = $("table"); if (!tb || !(/audit/i.test(P) || /audit/i.test(($("h1") || {}).textContent || ""))) return;
    var ths = $$("th", tb).map(function (t) { return t.textContent.trim().toLowerCase(); });
    function ix(re, d) { for (var i = 0; i < ths.length; i++) if (re.test(ths[i])) return i; return d; }
    var iT = ix(/time|when|date/, 0), iA = ix(/actor|user/, 1), iC = ix(/action/, 2), iR = ix(/result/, -1);
    var rows = $$("tbody tr", tb).map(function (r) { return $$("td", r).map(function (c) { return c.textContent.trim(); }); }).filter(function (r) { return r.length > 2; });
    if (!rows.length) return;
    var host = tb.closest(".tbl") || tb, g = grid(host.parentNode, host);
    var a = mk("Actions", g, 240, dBars), b = mk("Results", g, 240, dDonut), c = mk("Most active users", g, 200, dHbars), l = mk("Events per hour", g, 220, dLine);
    var ac = tally(rows.map(function (r) { return r[iC] || "?"; })), ak = top(ac, 8), note = "Based on the " + rows.length + " rows shown";
    a.set({ labels: ak, series: [{ n: "Events", c: COL[0], v: ak.map(function (k) { return ac[k]; }) }] }, [{ l: note, c: COL[0] }]);
    if (iR > -1) {
      var rc = tally(rows.map(function (r) { return (r[iR] || "?").split(":")[0].trim().toLowerCase(); })), rk = top(rc, 5);
      b.set({ parts: rk.map(function (k) { return { l: k, v: rc[k], c: resultColor(k) }; }), center: rows.length, sub: "events" }, rk.map(function (k) { return { l: k, c: resultColor(k), v: rc[k] }; }));
    } else b.set({ parts: [] }, []);
    var uc = tally(rows.map(function (r) { return r[iA] || "?"; })), uk = top(uc, 6), mx = uk.length ? uc[uk[0]] : 1;
    c.set({ rows: uk.map(function (k, i) { return { l: k, v: uc[k], max: mx, c: COL[i % COL.length] }; }) }, [], Math.max(60, uk.length * 30 + 16));
    var hc = {}; rows.forEach(function (r) { var m = /(\d{4}-\d{2}-\d{2})[ T](\d{2})/.exec(r[iT] || ""); if (m) { var k = m[1] + " " + m[2]; hc[k] = (hc[k] || 0) + 1; } });
    var hk = Object.keys(hc).sort().slice(-12);
    l.set({ labels: hk.map(function (k) { return k.slice(-2) + ":00"; }), vals: hk.map(function (k) { return hc[k]; }), c: COL[1] }, [{ l: "Events per hour", c: COL[1] }]);
  }

  /* =============== 9. PROFILE =============== */
  function profileCh() {
    if (!/^\/profile/.test(P)) return;
    var m = /joined:\s*(\d+)[\s\S]*?attended:\s*(\d+)/i.exec(($("main") || {}).textContent || ""); if (!m) return;
    var j = +m[1], at = +m[2], host = $("main .panel") || $("main"), g = grid(host, null), a = mk("My attendance", g, 230, dDonut, true);
    a.set({ parts: [{ l: "Attended", v: at, c: GREEN }, { l: "Missed", v: Math.max(0, j - at), c: RED }], center: j ? Math.round(at / j * 100) + "%" : "0%", sub: "attendance rate" },
      [{ l: "Attended", c: GREEN, v: at }, { l: "Missed", c: RED, v: Math.max(0, j - at) }]);
  }

  /* =============== charts on/off button + redraw on resize / theme change =============== */
  function toggle() {
    if (!charts.length) return;
    var root = D.documentElement, off = LS.g("charts_off", false); root.classList.toggle("charts-off", off);
    var fab = $(".fab"); if (!fab) { fab = h("div", { "class": "fab" }); D.body.appendChild(fab); }
    var b = btn("\uD83D\uDCCA", function () {
      off = !off; LS.s("charts_off", off); root.classList.toggle("charts-off", off);
      if (!off) charts.forEach(function (o) { o.render(true); }); X.toast(off ? "Charts hidden" : "Charts shown");
    }, ""); b.title = "Show / hide charts"; fab.insertBefore(b, fab.firstChild);
  }
  function wire() {
    var t; addEventListener("resize", function () { clearTimeout(t); t = setTimeout(function () { charts.forEach(function (o) { o.render(false); }); }, 200); });
    D.addEventListener("click", function (e) { if (e.target.closest && e.target.closest("#theme")) setTimeout(function () { charts.forEach(function (o) { o.render(false); }); }, 80); });
  }

  function go() {
    safe("sessionsCh", sessionsCh); safe("detailCh", detailCh); safe("myPassCh", myPassCh); safe("kioskCh", kioskCh);
    safe("dashCh", dashCh); safe("organizerCh", organizerCh); safe("rosterCh", rosterCh); safe("auditCh", auditCh); safe("profileCh", profileCh);
    safe("toggle", toggle); safe("wire", wire);
    X.charts = { list: charts, mk: mk, grid: grid, donut: dDonut, bars: dBars, hbars: dHbars, line: dLine };
    D.documentElement.setAttribute("data-plus", "6");
    console.log("EventSync plus.js v6 charts loaded on " + P + " (" + charts.length + " charts)");
  }
  if (D.readyState === "loading") D.addEventListener("DOMContentLoaded", go); else go();
})();
