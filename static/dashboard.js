"use strict";
(function () {
  var stage = document.getElementById("stage");
  var data = JSON.parse(stage.dataset.summary);
  var bars = document.getElementById("bars"), bx = bars.getContext("2d");
  var seats = document.getElementById("seats"), sx = seats.getContext("2d");
  var cam = { yaw: -.3, pitch: .42, zoom: .92, cy: .66 };
  var shown = {}, seatData = null, drag = null, soundOn = false, lastTotal = null, audioCtx = null;
  var pick = document.getElementById("pick"), pill = document.getElementById("status");

  function el(tag, text) { var e = document.createElement(tag); e.textContent = text; return e; }
  function sum(k) { return data.sessions.reduce(function (n, s) { return n + s[k]; }, 0); }

  function beep() {
    if (!soundOn) return;
    var o = audioCtx.createOscillator(), g = audioCtx.createGain();
    o.frequency.value = 880; g.gain.value = .1;
    o.connect(g); g.connect(audioCtx.destination); o.start(); o.stop(audioCtx.currentTime + .15);
  }

  function apply(d) {
    data = d;
    var total = sum("checked_in"), booked = sum("registered");
    if (lastTotal !== null && total > lastTotal) beep();
    lastTotal = total;
    document.getElementById("k-in").textContent = total;
    document.getElementById("k-booked").textContent = booked;
    document.getElementById("k-left").textContent = sum("seats_left");
    document.getElementById("k-wait").textContent = sum("waitlisted");
    document.getElementById("k-rate").textContent = (booked ? Math.round(100 * total / booked) : 0) + "%";
    document.getElementById("updated").textContent = "Last update: " + d.updated + " UTC";
    document.getElementById("reconcile").textContent = "Unique check-ins " + d.totals.unique +
      ", session total " + d.totals.sum + (d.totals.ok ? " - totals match" : " - MISMATCH");
    var news = document.getElementById("news");
    news.textContent = d.announcement; news.classList.toggle("hide", !d.announcement);
    var body = document.getElementById("rows"), keep = pick.value;
    body.textContent = ""; pick.textContent = "";
    d.sessions.forEach(function (s) {
      var tr = document.createElement("tr");
      [s.title, s.capacity, s.registered, s.checked_in, s.waitlisted].forEach(function (v) { tr.appendChild(el("td", v)); });
      body.appendChild(tr);
      var o = el("option", s.title); o.value = s.pid; pick.appendChild(o);
    });
    if (keep) pick.value = keep;
    loadSeats(); loadFeed();
  }

  function getJSON(url) { return fetch(url, { credentials: "same-origin" }).then(function (r) { if (!r.ok) throw r; return r.json(); }); }
  function loadSeats() {
    if (!pick.value) return;
    getJSON("/api/sessions/" + pick.value + "/seats").then(function (d) { seatData = d; drawSeats(); }).catch(function () {});
  }
  function loadFeed() {
    getJSON("/api/activity").then(function (list) {
      var feed = document.getElementById("feed");
      feed.textContent = "";
      list.forEach(function (a) {
        feed.appendChild(el("li", a.ts.slice(11) + "  " + a.actor + " - " + a.action + (a.title ? " (" + a.title + ")" : "") + " : " + a.result));
      });
    }).catch(function () {});
  }

  function frame() {
    var faces = [], n = data.sessions.length, gap = Math.min(170, 800 / Math.max(n, 1));
    var max = Math.max.apply(null, data.sessions.map(function (s) { return s.capacity; }).concat([1]));
    var floor = [];
    T3.box(floor, 0, -12, 0, gap * n / 2 + 30, 10, 90, [50, 65, 130], 1);
    var labels = [];
    data.sessions.forEach(function (s, i) {
      var x = (i - (n - 1) / 2) * gap, w = gap * .28;
      var t = shown[s.pid] || (shown[s.pid] = { r: 0, c: 0 });
      t.r += (s.registered - t.r) * .08; t.c += (s.checked_in - t.c) * .08;
      var H = 250 / max;
      T3.box(faces, x, 0, 30, w, s.capacity * H, 24, [150, 170, 255], .16);
      T3.box(faces, x, 0, 30, w * .8, t.r * H, 20, [80, 110, 255], .95);
      T3.box(faces, x, 0, -40, w * .8, t.c * H, 20, [30, 210, 140], 1);
      labels.push([x, s]);
    });
    bx.clearRect(0, 0, bars.width, bars.height);
    T3.draw(bx, floor, cam);
    T3.draw(bx, faces, cam);
    bx.fillStyle = "#fff"; bx.textAlign = "center"; bx.font = "15px Segoe UI, Arial";
    labels.forEach(function (l, i) {
      var q = T3.project([l[0], -40, -100], cam, bars.width, bars.height);
      bx.fillText(l[1].title.slice(0, 18), q[0], q[1] + (i % 2) * 18);
      bx.fillText(l[1].checked_in + " / " + l[1].capacity, q[0], q[1] + (i % 2) * 18 + 18);
    });
    if (!drag) cam.yaw = -.3 + Math.sin(Date.now() / 4000) * .12 + (cam.turn || 0);
    requestAnimationFrame(frame);
  }

  function drawSeats() {
    var d = seatData, faces = [], cols = Math.ceil(Math.sqrt(d.capacity * 1.6)), rows = Math.ceil(d.capacity / cols);
    var step = Math.min(44, 500 / cols, 300 / rows);
    for (var i = 0; i < d.capacity; i++) {
      var x = (i % cols - (cols - 1) / 2) * step, z = (Math.floor(i / cols) - (rows - 1) / 2) * step * 1.3;
      var rgb = i < d.checked_in ? [30, 200, 130] : (i < d.booked ? [70, 100, 255] : [160, 165, 190]);
      T3.box(faces, x, 0, z, step * .32, step * .2, step * .32, rgb, 1);
      T3.box(faces, x, step * .2, z + step * .3, step * .32, step * .5, step * .08, rgb, 1);
    }
    sx.clearRect(0, 0, seats.width, seats.height);
    T3.draw(sx, faces, { yaw: -.25, pitch: .75, zoom: 1.05, cy: .5 });
    document.getElementById("seat-title").textContent = "3D seat map - " + d.title;
  }

  bars.addEventListener("pointerdown", function (e) { drag = [e.clientX, e.clientY]; bars.setPointerCapture(e.pointerId); });
  bars.addEventListener("pointerup", function () { cam.turn = cam.yaw + .3 - Math.sin(Date.now() / 4000) * .12; drag = null; });
  bars.addEventListener("pointermove", function (e) {
    if (!drag) return;
    cam.yaw += (e.clientX - drag[0]) * .008;
    cam.pitch = Math.max(.1, Math.min(1.1, cam.pitch + (e.clientY - drag[1]) * .005));
    drag = [e.clientX, e.clientY];
  });
  bars.addEventListener("wheel", function (e) {
    e.preventDefault(); cam.zoom = Math.max(.5, Math.min(1.8, cam.zoom - e.deltaY * .001));
  }, { passive: false });
  pick.addEventListener("change", loadSeats);
  document.getElementById("full").addEventListener("click", function () {
    if (document.fullscreenElement) document.exitFullscreen(); else stage.requestFullscreen();
  });
  document.getElementById("sound").addEventListener("click", function () {
    soundOn = !soundOn;
    if (soundOn) { audioCtx = audioCtx || new AudioContext(); audioCtx.resume(); }
    this.textContent = "Sound: " + (soundOn ? "on" : "off");
  });

  function status(cls, text) { pill.className = "pill " + cls; pill.textContent = text; }
  var es = new EventSource("/stream");
  es.onopen = function () { status("live", "Live"); };
  es.onmessage = function (e) { status("live", "Live"); apply(JSON.parse(e.data)); };
  es.onerror = function () { status("off", "Disconnected"); };
  setInterval(function () {
    if (es.readyState === 1) return;
    getJSON("/api/summary").then(function (d) { apply(d); status("", "Polling"); }).catch(function () { status("off", "Disconnected"); });
  }, 5000);

  apply(data);
  frame();
})();
