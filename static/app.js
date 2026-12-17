"use strict";
(function () {
  var root = document.documentElement;
  function load() { try { return localStorage.getItem("theme"); } catch (e) { return null; } }
  if (load() === "dark") root.classList.add("dark");
  document.getElementById("theme").addEventListener("click", function () {
    var d = root.classList.toggle("dark");
    try { localStorage.setItem("theme", d ? "dark" : "light"); } catch (e) {}
  });

  document.querySelectorAll(".tilt").forEach(function (c) {
    c.addEventListener("mousemove", function (e) {
      var r = c.getBoundingClientRect();
      var x = (e.clientX - r.left) / r.width - 0.5, y = (e.clientY - r.top) / r.height - 0.5;
      c.style.transform = "perspective(700px) rotateY(" + x * 14 + "deg) rotateX(" + -y * 14 + "deg)";
    });
    c.addEventListener("mouseleave", function () { c.style.transform = ""; });
  });

  var print = document.getElementById("print");
  if (print) print.addEventListener("click", function () { window.print(); });

  var csrf = document.querySelector('meta[name="csrf"]').content;
  function post(url, body) {
    return fetch(url, { method: "POST", credentials: "same-origin",
      headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf }, body: JSON.stringify(body || {}) })
      .then(function (r) { return r.json(); });
  }

  var pass = document.getElementById("pass");
  if (pass) {
    var left = 0, busy = false;
    var msg = document.getElementById("msg"), tok = document.getElementById("token");
    var qr = document.getElementById("qr"), count = document.getElementById("count");
    var refresh = function () {
      busy = true;
      post(pass.dataset.url).then(function (d) {
        busy = false;
        msg.textContent = d.message;
        tok.textContent = d.state === "ready" ? d.token : (d.state === "checked_in" ? "✔" : "-");
        qr.classList.toggle("hide", !d.qr);
        if (d.qr) qr.src = d.qr;
        left = d.state === "ready" ? d.expires_in : (d.state === "waitlisted" ? 10 : 0);
      }).catch(function () { busy = false; left = 5; msg.textContent = "Disconnected. Trying again..."; });
    };
    setInterval(function () {
      if (left > 0 && !busy) { left -= 1; count.textContent = "Refresh in " + left + " s"; if (!left) refresh(); }
    }, 1000);
    refresh();
  }

  var form = document.getElementById("kiosk");
  if (form) {
    var key = function () {
      var a = new Uint32Array(4); crypto.getRandomValues(a);
      return Array.prototype.map.call(a, function (n) { return n.toString(36); }).join("").slice(0, 32);
    };
    var idem = key(), out = document.getElementById("result");
    var show = function (cls, text) { out.className = "flash " + cls; out.textContent = text; };
    form.elements.token.addEventListener("input", function () { idem = key(); });
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var f = form.elements;
      post("/api/checkin", { session: f.session.value, token: f.token.value, kiosk: f.kiosk.value, idem: idem })
        .then(function (d) {
          show(d.code === "accepted" ? "ok" : (d.code === "duplicate" ? "warn" : "bad"),
               d.message + (d.name ? " - " + d.name : ""));
          f.token.value = ""; f.token.focus(); idem = key();
        })
        .catch(function () { show("bad", "Disconnected. Press Check in again, it will not count twice."); });
    });
  }
})();
/* Mini 3D icons: Register, My pass, Sessions, Check-in, Organizer */
(function () {
  var me = document.currentScript, p = location.pathname.replace(/\/+$/, "");
  var kind = p === "/register" ? "register" : /^\/my-pass(\/|$)/.test(p) ? "pass" :
    p === "/sessions" ? "sessions" : p === "/check-in" ? "kiosk" : p === "/organizer" ? "organizer" : "";
  var h = document.querySelector("main h1");
  if (!kind || !h || !me) return;
  var BLUE = [59, 91, 253], VIOLET = [139, 61, 255], GREEN = [40, 190, 110];
  var models = {
    register: function (f) { T3.box(f, 0, -34, 0, 22, 40, 14, BLUE, .9); T3.box(f, 0, 10, 0, 14, 26, 14, VIOLET, .9); },
    pass: function (f) { T3.box(f, 0, -8, 0, 38, 8, 24, BLUE, .9); T3.box(f, 0, 0, 0, 14, 3, 10, GREEN, .95); },
    sessions: function (f) {
      T3.box(f, -26, -30, 0, 10, 30, 10, BLUE, .9); T3.box(f, 0, -30, 0, 10, 56, 10, VIOLET, .9);
      T3.box(f, 26, -30, 0, 10, 42, 10, GREEN, .9);
    },
    kiosk: function (f) {
      [[-14, -14, BLUE], [14, -14, BLUE], [-14, 14, BLUE], [14, 14, GREEN]].forEach(function (c) {
        T3.box(f, c[0], -12, c[1], 11, 22, 11, c[2], .9);
      });
    },
    organizer: function (f) {
      T3.box(f, 0, -34, 0, 36, 14, 24, BLUE, .9); T3.box(f, 0, -18, 0, 28, 14, 18, VIOLET, .9);
      T3.box(f, 0, -2, 0, 20, 14, 12, BLUE, .9); T3.box(f, 0, 14, 0, 12, 14, 8, GREEN, .9);
    }
  };
  function start() {
    var c = document.createElement("canvas");
    c.width = 96; c.height = 96; c.setAttribute("aria-hidden", "true");
    c.style.width = "48px"; c.style.height = "48px"; c.style.flex = "none";
    h.style.display = "flex"; h.style.alignItems = "center"; h.style.gap = "12px";
    if (h.parentNode.classList.contains("center")) h.style.justifyContent = "center";
    h.insertBefore(c, h.firstChild);
    var ctx = c.getContext("2d"), cam = { yaw: .6, pitch: .5, zoom: .8, cy: .5 };
    (function spin() {
      var faces = [];
      models[kind](faces);
      ctx.clearRect(0, 0, c.width, c.height);
      T3.draw(ctx, faces, cam);
      cam.yaw += .015;
      requestAnimationFrame(spin);
    })();
  }
  if (window.T3) start();
  else { var s = document.createElement("script"); s.src = me.src.replace("app.js", "three.js"); s.onload = start; document.head.appendChild(s); }
})();