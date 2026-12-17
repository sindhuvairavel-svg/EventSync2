"use strict";
/* Tiny 3D engine on a 2D canvas. No downloads, no WebGL: works on old laptops. */
window.T3 = (function () {
  function project(p, cam, w, h) {
    var x = p[0] * Math.cos(cam.yaw) - p[2] * Math.sin(cam.yaw);
    var z = p[0] * Math.sin(cam.yaw) + p[2] * Math.cos(cam.yaw);
    var y = p[1] * Math.cos(cam.pitch) + z * Math.sin(cam.pitch);
    z = z * Math.cos(cam.pitch) - p[1] * Math.sin(cam.pitch);
    var k = cam.zoom * 900 / (900 + z);
    return [w / 2 + x * k, h * cam.cy - y * k, z];
  }
  function box(faces, x, y, z, sx, sy, sz, rgb, alpha) {
    var v = [];
    for (var i = 0; i < 8; i++) v.push([x + (i & 1 ? sx : -sx), y + (i & 2 ? sy : 0), z + (i & 4 ? sz : -sz)]);
    [[0, 1, 3, 2, .8], [4, 6, 7, 5, .7], [0, 2, 6, 4, .6], [1, 5, 7, 3, .9], [2, 3, 7, 6, 1.15]].forEach(function (f) {
      faces.push({ p: [v[f[0]], v[f[1]], v[f[2]], v[f[3]]], rgb: rgb, s: f[4], a: alpha });
    });
  }
  function draw(ctx, faces, cam) {
    var w = ctx.canvas.width, h = ctx.canvas.height;
    faces.forEach(function (f) {
      f.q = f.p.map(function (p) { return project(p, cam, w, h); });
      f.d = (f.q[0][2] + f.q[1][2] + f.q[2][2] + f.q[3][2]) / 4;
    });
    faces.sort(function (a, b) { return b.d - a.d; });
    faces.forEach(function (f) {
      ctx.beginPath();
      f.q.forEach(function (q, i) { if (i) ctx.lineTo(q[0], q[1]); else ctx.moveTo(q[0], q[1]); });
      ctx.closePath();
      var c = f.rgb.map(function (n) { return Math.min(255, Math.round(n * f.s)); });
      ctx.fillStyle = "rgba(" + c.join(",") + "," + f.a + ")";
      ctx.fill();
      ctx.strokeStyle = "rgba(255,255,255," + (f.a < .5 ? .25 : .12) + ")";
      ctx.stroke();
    });
  }
  return { project: project, box: box, draw: draw };
})();
(function () {
  var c = document.getElementById("cube");
  if (!c) return;
  var ctx = c.getContext("2d"), cam = { yaw: 0, pitch: .5, zoom: 1.2, cy: .68 };
  (function spin() {
    var faces = [];
    T3.box(faces, 0, -40, 0, 45, 90, 45, [110, 80, 255], .85);
    ctx.clearRect(0, 0, c.width, c.height);
    cam.yaw += .012;
    T3.draw(ctx, faces, cam);
    requestAnimationFrame(spin);
  })();
})();
