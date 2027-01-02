/* A Hub you can press, for the Xombie OS website. It is a copy of the real Hub's screens (overlay/usr/bin/
 * xombie-hub): same colors, fonts, icons, moving strips and Summon ranking. Apps do not run here, so only
 * things that work are shown. XombieDemo(element, {assets: folder URL, clips: folder URL of the boot clips}) */
(function () {
  "use strict";
  var ICONS = "about advanced bluetooth browser clock display files ghost graveyard hub link mods password radar remote settings sound storage terminal updates wifi zombie".split(" ");
  var STILL = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
  var BASE = { top: "#0a2a2b", middle: "#061b1c", bottom: "#03100f", tile: "rgba(13,68,70,.55)", edge: "rgba(43,111,108,.8)",
    lit: "rgba(21,128,123,.95)", row: "rgba(21,128,123,.9)", entry: "#0b3b3c", clock: "#eaf7f2", status: "#86b6ac", dim: "#8fc2b8" };
  var THEMES = [
    { id: "teal", name: "Teal Crypt", accent: "#9eff59" },
    { id: "moonlight", name: "Moonlight", accent: "#8fd3ff" },
    { id: "dusk", name: "Dusk", accent: "#ff9d5c" },
    { id: "christmas", name: "Christmas Lights", accent: "#ffd24a", top: "#0f3a20", middle: "#08210f", bottom: "#030d07", decor: "lights",
      tile: "rgba(107,22,22,.6)", edge: "rgba(168,58,50,.85)", lit: "rgba(179,33,31,.95)", row: "rgba(161,29,29,.9)", entry: "#3a1210" },
    { id: "witching", name: "Witching Hour", accent: "#d69eff", top: "#3b1d69", middle: "#1c0d38", bottom: "#0a0416", decor: "bats",
      tile: "rgba(56,32,107,.6)", edge: "rgba(117,80,184,.7)", lit: "rgba(106,53,176,.95)", row: "rgba(91,45,160,.9)", entry: "#2b1554",
      clock: "#d9c8f2", status: "#d9c8f2", dim: "#b7a2dc" },
    { id: "candles", name: "Candlelight Vigil", accent: "#ffc275", top: "#4a1a10", middle: "#230b09", bottom: "#0c0303", decor: "candles",
      tile: "rgba(75,28,18,.6)", edge: "rgba(150,81,42,.7)", lit: "rgba(148,64,26,.95)", row: "rgba(127,54,24,.9)", entry: "#451a10",
      clock: "#ecd2b4", status: "#ecd2b4", dim: "#cfab88" },
    { id: "newyear", name: "New Year", accent: "#ffd35a", top: "#1c2356", middle: "#0c1030", bottom: "#04050f", decor: "fireworks",
      tile: "rgba(29,38,96,.6)", edge: "rgba(77,91,176,.7)", lit: "rgba(52,70,180,.95)", row: "rgba(47,63,159,.9)", entry: "#161d4d",
      clock: "#e6e2cf", status: "#e6e2cf", dim: "#b3b9dc" }
  ];
  var MODS = [
    { id: "amber-crt", name: "Amber CRT", what: "theme", about: "An old amber monitor left on in the crypt. Plain, dark and easy on the eyes.",
      theme: { accent: "#ffb000", top: "#211700", middle: "#0e0a00", bottom: "#040300" } },
    { id: "blood-moon", name: "Blood Moon", what: "theme, boot", clip: "mod-blood-moon", about: "A blood-red Hub with bats, and a red-sky boot screen.",
      theme: { accent: "#ff4d5e", top: "#2b0a10", middle: "#1b0609", bottom: "#0d0204", decor: "bats" } },
    { id: "frostbite", name: "Frostbite", what: "theme, boot", clip: "mod-frostbite", about: "An ice-blue Hub with falling snow, and a boot screen buried in it.",
      theme: { accent: "#bfeaff", top: "#1b4663", middle: "#0c2438", bottom: "#040d17", decor: "snow" } },
    { id: "mr-bones", name: "Mr. Bones", what: "boot", about: "A skeleton climbs out of the grave, waves, and goes back in his hole. Switch him on, then press Boot it.",
      boot: "mod-mr-bones" },
    { id: "pumpkin-patch", name: "Pumpkin Patch", what: "theme", about: "Halloween all year: pumpkin orange by candlelight.",
      theme: { accent: "#ff9326", top: "#3d2208", middle: "#1e1005", bottom: "#0a0502", decor: "candles" } }
  ];
  var SIZES = [[1, "Small"], [1.25, "Normal"], [1.5, "Large"], [2, "Huge"]];
  var ZONES = [["America/New_York", "Eastern"], ["America/Chicago", "Central"], ["America/Denver", "Mountain"], ["America/Phoenix", "Arizona"],
    ["America/Los_Angeles", "Pacific"], ["America/Anchorage", "Alaska"], ["Pacific/Honolulu", "Hawaii"], ["Europe/London", "UK"],
    ["Europe/Berlin", "Central Europe"], ["Asia/Tokyo", "Japan"], ["Australia/Sydney", "Sydney"], ["UTC", "UTC"]];
  var WORDS = { "Wi-Fi": "internet network wireless online", "Bluetooth": "headphones speaker pair", "Sound": "volume audio mute headphones",
    "Display": "screen brightness bright dim", "Storage": "space disk card memory clean full", "Theme": "color colour look wallpaper",
    "Text size": "font bigger smaller scale zoom letters", "Mods": "themes plugins gallery", "Date & time": "clock hour timezone",
    "About": "version info model", "Power": "off reboot turn", "Time zone": "clock hour city", "Shut down": "off poweroff turn",
    "Restart": "reboot again boot", "Quick panel": "volume brightness" };
  var COLORS = [[255, 59, 48], [77, 242, 89], [255, 209, 64], [77, 158, 255], [255, 115, 217]];

  function hexes(h) { return [1, 3, 5].map(function (i) { return parseInt(h.substr(i, 2), 16); }); }
  function mix(a, b, p) { a = hexes(a); b = hexes(b); return a.map(function (v, i) { return Math.round(v * (1 - p) + b[i] * p); }); }
  function rgba(c, a) { return "rgba(" + c.join(",") + "," + a + ")"; }
  function modLook(t) {                                   // the same sums the Hub does for a theme mod
    var m = t.middle, a = t.accent, dim = rgba(mix("#b4b4b4", a, 0.4), 1), clock = rgba(mix("#f0f0f0", a, 0.25), 1);
    return Object.assign({}, t, { tile: rgba(mix(m, a, 0.14), 0.6), edge: rgba(mix(m, a, 0.34), 0.8), lit: rgba(mix(m, a, 0.42), 0.95),
      row: rgba(mix(m, a, 0.42), 0.9), entry: rgba(mix(m, a, 0.14), 1), clock: clock, status: clock, dim: dim });
  }

  /* ---- Summon's matching, as on the device ---- */
  function plain(t) { return t.toLowerCase().replace(/[^a-z0-9]/g, ""); }
  function near(a, b) {
    if (Math.abs(a.length - b.length) > 1) return false;
    var i = 0; while (i < Math.min(a.length, b.length) && a[i] === b[i]) i++;
    var x = a.slice(i), y = b.slice(i);
    return x.slice(1) === y.slice(1) || x.slice(1) === y || x === y.slice(1) || (x.length > 1 && x[0] === y[1] && x[1] === y[0] && x.slice(2) === y.slice(2));
  }
  function score(query, name, words) {
    var q = plain(query), n = plain(name), best = 0;
    if (!q) return 0;
    var parts = name.split(/[^A-Za-z0-9]+/).map(plain).filter(Boolean), extra = (words || "").split(" ").map(plain).filter(Boolean);
    function starts(list, t) { return list.some(function (w) { return w.indexOf(t) === 0; }); }
    if (n === q) best = 100;
    else if (n.indexOf(q) === 0) best = 90;
    else if (starts(parts, q)) best = 75;
    else if (q.length > 1 && parts.map(function (w) { return w[0]; }).join("").indexOf(q) === 0) best = 62;
    else if (q.length > 1 && n.indexOf(q) >= 0) best = 55;
    else if (q.length > 1 && starts(extra, q)) best = 50;
    else {
      var typed = query.split(/\s+/).map(plain).filter(Boolean);
      if (typed.length > 1 && typed.every(function (t) { return starts(parts.concat(extra), t) || (t.length > 1 && n.indexOf(t) >= 0); }))
        best = typed.every(function (t) { return starts(parts, t); }) ? 72 : 58;
      else if (q.length > 2 && [n].concat(parts).some(function (w) {
        return w[0] === q[0] && [-1, 0, 1].some(function (d) { return near(q, w.slice(0, q.length + d)); }); })) best = 30;
      else return 0;
    }
    return best - Math.min(8, Math.floor(n.length / 6));
  }

  /* ---- the moving strips ---- */
  var H = 34, TAU = Math.PI * 2, sin = Math.sin;
  function dot(c, x, y, r) { c.beginPath(); c.arc(x, y, r, 0, TAU); c.fill(); }
  function glow(c, x, y, r, rgb, a) {
    if (r <= 0) return;
    var g = c.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, rgba(rgb, a)); g.addColorStop(1, rgba(rgb, 0)); c.fillStyle = g; dot(c, x, y, r);
  }
  function bat(c, x, y, s, flap) {
    var tip = -0.75 * flap * s;
    c.save(); c.translate(x, y); c.beginPath();
    [-1, 1].forEach(function (k) {
      c.moveTo(0, -0.15 * s);
      c.bezierCurveTo(k * 0.45 * s, tip - 0.35 * s, k * 0.9 * s, tip - 0.25 * s, k * 1.45 * s, tip);
      c.bezierCurveTo(k * 1.15 * s, tip + 0.12 * s, k * s, tip + 0.3 * s, k * 0.95 * s, tip * 0.6 + 0.45 * s);
      c.bezierCurveTo(k * 0.75 * s, tip * 0.5 + 0.18 * s, k * 0.55 * s, 0.1 * s, k * 0.45 * s, 0.42 * s);
      c.bezierCurveTo(k * 0.3 * s, 0.2 * s, k * 0.1 * s, 0.25 * s, 0, 0.4 * s);
      c.closePath();
    });
    c.fill(); c.beginPath(); c.ellipse(0, 0.05 * s, 0.2 * s, 0.32 * s, 0, 0, TAU); c.fill(); c.beginPath();
    [-1, 1].forEach(function (k) { c.moveTo(k * 0.18 * s, -0.12 * s); c.lineTo(k * 0.17 * s, -0.5 * s); c.lineTo(0, -0.24 * s); });
    c.fill(); c.restore();
  }
  var DRAW = {
    lights: [700, function (c, w, step) {
      function wire(x) { var span = w / 4; return 3 + 9 * sin(Math.PI * ((x % span) / span)); }
      c.strokeStyle = "rgba(5,13,8,.95)"; c.lineWidth = 1.6; c.beginPath(); c.moveTo(0, wire(0));
      for (var x = 0; x < w + 4; x += 4) c.lineTo(x, wire(x));
      c.stroke();
      for (var i = 0; i < 13; i++) {
        var bx = w * (i + 0.5) / 13, y = wire(bx), b = (i + step) % 3 ? 1 : 0.72, rgb = COLORS[(i + step) % 5];
        c.fillStyle = rgba(rgb, 0.3 * b); dot(c, bx, y + 10, 12);
        c.fillStyle = "#1a1f1a"; c.fillRect(bx - 2.5, y - 0.5, 5, 4);
        c.save(); c.translate(bx, y + 10); c.scale(1, 1.45);
        c.fillStyle = rgba(rgb.map(function (v) { return Math.round(v * b); }), 1); dot(c, 0, 0, 4.8);
        c.fillStyle = "rgba(255,255,255," + 0.55 * b + ")"; dot(c, -1.3, -1.6, 1.2); c.restore();
      }
    }],
    bats: [110, function (c, w, step) {
      for (var i = 0; i < 16; i++) {
        c.fillStyle = ((step >> 2) + i) % 7 ? "rgba(255,242,255,.75)" : "rgba(255,242,255,.2)";
        dot(c, (i * 97 + 31) % Math.floor(w), 3 + (i * 13) % (H - 10), 0.7 + (i % 3) * 0.3);
      }
      var mx = w * 0.79, my = H / 2; glow(c, mx, my, 17, [242, 217, 255], 0.75);
      c.fillStyle = "#faedcc"; dot(c, mx, my, 13); c.fillStyle = "rgba(184,158,140,.45)";
      [[-4, -3, 3], [4, 4, 2.4], [3, -6, 1.5], [-5, 5, 1.6]].forEach(function (d) { dot(c, mx + d[0], my + d[1], d[2]); });
      c.fillStyle = "#090312";
      [[3.4, 12, 12, 0.95], [2.5, 22, 9, 1.15], [4.3, 16, 10.5, 0.85], [2.9, 24, 8, 1.3], [3.8, 10, 8.5, 1.05], [2.2, 18, 7, 1.2]].forEach(function (b, k) {
        var span = w + 60, x = span - ((step * b[0] + k * span / 6 + k * k * 17) % span) - 30;
        bat(c, x, b[1] + 3.5 * sin(step * 0.16 + k * 1.9), b[2], sin(step * b[3] + k));
      });
    }],
    fireworks: [90, function (c, w, step) {
      for (var i = 0; i < 14; i++) { c.fillStyle = (Math.floor(step / 5) + i) % 6 ? "rgba(204,217,255,.5)" : "rgba(204,217,255,.15)"; dot(c, (i * 89 + 17) % Math.floor(w), 3 + (i * 11) % (H - 8), 0.7); }
      c.lineCap = "round";
      for (i = 0; i < 8; i++) {
        var t = step + i * 41, rnd = Math.floor(t / 30) * 7 + i * 13, age = t % 30;
        var x = (i + 0.5) * w / 8 + (rnd * 29 % 31) - 15, y = 12 + rnd * 17 % 8, col = COLORS[rnd % 5], other = COLORS[(Math.floor(rnd / 3) + 2) % 5];
        if (age < 6) {
          var ry = H - (H - y) * (age + 1) / 7; c.strokeStyle = "rgba(255,191,89,.8)"; c.lineWidth = 1.3;
          c.beginPath(); c.moveTo(x, ry); c.lineTo(x, Math.min(H, ry + 7)); c.stroke(); continue;
        }
        var b = age - 6; if (b > 19) continue;
        var fade = Math.max(0, 1 - b / 20);
        if (b < 5) glow(c, x, y, 16, [255, 242, 204], 0.75 - b * 0.14);
        glow(c, x, y, 16, col, 0.4 * fade);
        var rays = 12 + rnd % 3 * 2, reach = 19 * (1 - Math.pow(0.72, b + 1));
        for (var k = 0; k < rays; k++) {
          var a = TAU * k / rays + rnd, far = reach * (k % 2 ? 1 : 0.66), px = x + Math.cos(a) * far * 1.25, py = y + sin(a) * far * 0.85 + b * b * 0.022, cc = k % 2 ? col : other;
          if (b < 9) { c.strokeStyle = rgba(cc, 0.55 * fade); c.lineWidth = 1.2; c.beginPath(); c.moveTo(x + (px - x) * 0.45, y + (py - y) * 0.45); c.lineTo(px, py); c.stroke(); }
          else if ((k + b) % 3 === 0) continue;
          c.fillStyle = rgba(b < 4 ? cc.map(function (v) { return Math.round(0.35 * v + 166); }) : cc, Math.min(1, fade * 1.4)); dot(c, px, py, b < 12 ? 1.5 : 1.1);
        }
      }
    }],
    candles: [140, function (c, w, step) {
      c.fillStyle = "rgba(13,4,3,.9)"; c.fillRect(0, H - 3, w, 3);
      var turn = Math.floor(step / 60), phase = step % 60, out = turn ? (turn * 7 + 3) % 11 : -1;
      for (var i = 0; i < 11; i++) {
        var x = w * (i + 0.5) / 11 + ((i * 29) % 9 - 4), tall = 8 + (i * 11) % 9, top = H - 3 - tall, half = 3.6 + (i % 3) * 0.6, lit = !(i === out && phase < 16);
        var f = 0.5 + 0.3 * sin(step * 0.9 + i * 2.3) + 0.2 * sin(step * 2.1 + i * 5.1);
        if (lit) glow(c, x, top - 3, Math.min(top - 3, 13 + 2 * f), [255, 158, 56], 0.42 + 0.2 * f);
        var g = c.createLinearGradient(0, top, 0, H - 3); g.addColorStop(0, lit ? "#ffe6b3" : "#9e8066"); g.addColorStop(1, lit ? "#a87552" : "#73523d");
        c.fillStyle = g; c.fillRect(x - half, top, 2 * half, tall); dot(c, x - half + 1.1, top + 3 + i % 4, 1.5); dot(c, x + half - 0.8, top + 2 + (i * 3) % 5, 1.3);
        c.fillStyle = "#1a0d08"; c.fillRect(x - 0.5, top - 2.2, 1, 2.4);
        if (lit) {
          var lean = 1.5 * sin(step * 0.55 + i * 1.7), high = 7.5 + 2.5 * f;
          [[1, "#ff8c1f"], [0.62, "#ffe073"]].forEach(function (p) {
            var s = p[0], ht = high * s, wd = 2.7 * s; c.beginPath(); c.moveTo(x + lean * s, top - 1.2 - ht);
            c.bezierCurveTo(x + wd * 0.5, top - 1 - ht * 0.6, x + wd, top - 1 - ht * 0.35, x, top - 0.8);
            c.bezierCurveTo(x - wd, top - 1 - ht * 0.35, x - wd * 0.5, top - 1 - ht * 0.6, x + lean * s, top - 1.2 - ht);
            c.fillStyle = p[1]; c.fill();
          });
        } else {
          c.lineWidth = 1.1; c.strokeStyle = "rgba(217,204,199," + 0.55 * (1 - phase / 16) + ")"; c.beginPath(); c.moveTo(x, top - 3);
          for (var k = 1; k < 7; k++) c.lineTo(x + 1.8 * sin(k * 1.1 + step * 0.5), top - 3 - k * 2);
          c.stroke();
        }
      }
    }],
    snow: [140, function (c, w, step) {
      for (var i = 0; i < 46; i++) {
        var n = i % 3, y = (i * 53 % H + step * (0.7 + 0.45 * n)) % (H + 4) - 2, x = (i * 137 % Math.floor(w) + 5 * sin(step * 0.09 + i) + step * 0.35 * (n + 1)) % w;
        c.fillStyle = "rgba(255,255,255," + (0.45 + 0.25 * n) + ")"; dot(c, x, y, 0.8 + 0.55 * n);
      }
      c.beginPath(); c.moveTo(0, H); for (x = 0; x < w + 8; x += 8) c.lineTo(x, H - 4 - 2.2 * sin(x * 0.045) - 1.4 * sin(x * 0.11 + 1));
      c.lineTo(w, H); c.closePath(); c.fillStyle = "rgba(235,247,255,.92)"; c.fill();
    }]
  };

  var CSS = `
:host { display: block; }
* { box-sizing: border-box; }
.frame { position: relative; width: 100%; aspect-ratio: 1/1; overflow: hidden; background: #000; border: 4px solid #e9e4f5; box-shadow: 10px 10px 0 #5b2a86; outline: none; cursor: default; user-select: none; -webkit-user-select: none; }
.frame:focus-within { border-color: #8cff5a; }
.stage { position: absolute; left: 0; top: 0; transform-origin: 0 0; overflow: hidden; font-family: XD, sans-serif; color: #eafff8; outline: none;
  background: radial-gradient(circle at 50% 0%, var(--top) 0%, var(--middle) 70%, var(--bottom) 100%); display: flex; flex-direction: column; padding: 8px 10px 10px; }
.head { display: flex; justify-content: space-between; align-items: center; height: 42px; flex: none; }
.word { font: 24px/1 XCreep, cursive; color: var(--accent); text-shadow: 0 0 10px var(--accent); }
.right { text-align: right; } .clock { font: 17px/1.25 XMeta, serif; color: var(--clock); } .stat { font-size: 11px; line-height: 1.3; color: var(--status); white-space: nowrap; }
canvas { display: block; width: 100%; height: 34px; flex: none; }
.title { font: 13px/1.5 XMeta, serif; color: var(--dim); margin: 2px 0 4px; flex: none; }
.note { font-size: 12px; line-height: 1.35; color: var(--dim); margin-bottom: 6px; flex: none; }
.page { flex: 1; min-height: 0; overflow-y: auto; scrollbar-width: none; padding: 2px; margin: 0 -2px; } .page::-webkit-scrollbar { display: none; }
.grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 9px; }
.tile { height: 91px; display: flex; flex-direction: column; align-items: center; justify-content: center; border-radius: 16px; background: var(--tile); border: 2px solid var(--edge); box-shadow: 0 2px 8px rgba(0,0,0,.35); transition: background-color .12s, border-color .12s, box-shadow .14s; cursor: pointer; text-align: center; min-width: 0; }
.tile.on { background: var(--lit); border-color: var(--accent); box-shadow: 0 0 16px var(--accent); }
.tile.carry { border: 3px dashed #c79bff; background: rgba(91,42,134,.55); box-shadow: none; }
.tile b { font-size: 13px; line-height: 1.35; } .tile span { font-size: 10px; line-height: 1.3; color: var(--dim); }
.ic { width: 34px; height: 34px; background-repeat: no-repeat; flex: none; margin-bottom: 3px; } .row .ic { width: 24px; height: 24px; margin: 0 8px 0 0; }
.row { display: flex; align-items: center; justify-content: space-between; gap: 8px; border-radius: 10px; padding: 9px 10px; margin: 1px 0; cursor: pointer; font-size: 13px; }
.row b { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; } .row span { font-size: 12px; color: var(--dim); white-space: nowrap; }
.row.on { background: var(--row); box-shadow: 0 0 12px var(--accent); }
.meter { width: 150px; height: 14px; border-radius: 7px; border: 1px solid var(--accent); background: rgba(234,255,248,.14); overflow: hidden; } .meter i { display: block; height: 100%; background: var(--accent); }
input { width: 100%; font: 16px XD, sans-serif; color: #eafff8; background: var(--entry); border: 2px solid var(--accent); border-radius: 10px; padding: 8px 10px; outline: none; caret-color: var(--accent); margin-bottom: 6px; flex: none; user-select: text; -webkit-user-select: text; }
.hint { align-self: center; flex: none; margin-top: 7px; font-size: 11px; line-height: 1.3; font-weight: bold; color: #03201e; background: var(--accent); opacity: .93; border-radius: 14px; padding: 4px 12px; text-align: center; }
.stage.quick .row { padding: 9px 14px; } .stage.quick .row b { font-size: 22px; } .stage.quick .row span { font-size: 20px; color: #eafff8; font-weight: bold; }
.stage.quick .meter { width: 130px; height: 20px; border-radius: 10px; } .qt { font: 26px/1.6 XMeta, serif; color: var(--accent); text-align: center; flex: none; margin: 4px 0 8px; }
.dark { position: absolute; inset: 0; background: #000; pointer-events: none; }
.boot { position: absolute; inset: 0; background: #000; display: none; align-items: center; justify-content: center; color: #6c7a75; font: 16px XD, sans-serif; text-align: center; cursor: pointer; }
.boot img { width: 100%; height: 100%; object-fit: cover; display: block; }
@media (prefers-reduced-motion: reduce) { .tile { transition: none; } }`;

  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }

  window.XombieDemo = function (host, opt) {
    var A = opt.assets, root = host.attachShadow ? host.attachShadow({ mode: "open" }) : host;
    [["XCreep", "creepster", "400"], ["XMeta", "metamorphous", "400"], ["XD", "dejavu", "400"], ["XD", "dejavu-bold", "700"]].forEach(function (f) {
      try { var ff = new FontFace(f[0], "url(" + A + f[1] + ".woff2)", { weight: f[2] }); document.fonts.add(ff); ff.load().catch(function () {}); } catch (e) {}
    });
    root.appendChild(el("style", "", CSS));
    var frame = el("div", "frame"), stage = el("div", "stage"), dark = el("div", "dark"), boot = el("div", "boot");
    stage.tabIndex = 0; stage.setAttribute("role", "application");
    stage.setAttribute("aria-label", "Xombie OS Hub demo. Arrow keys or W A S D move, Enter opens, Escape goes back, Space searches.");
    frame.appendChild(stage); frame.appendChild(dark); frame.appendChild(boot); root.appendChild(frame);

    var st = { page: "home", sel: 0, theme: "teal", modsHave: [], bootMod: null, size: 2, vol: 65, mute: false, bright: 100, wifi: true, net: "Graveyard", bt: true,
      buds: true, tz: null, cleaned: false, order: null, carry: null, from: "home", mod: null, off: false, booting: false, used: [] };
    var ui = {}, rows = [], flashT = 0, callT = 0, step = 0, visible = true, last = {};

    /* ---- pages: each gives tiles [name, sub, icon, action] or rows [name, right, action, icon] ---- */
    function T(name, sub, icon, act) { return { name: name, sub: sub, icon: icon, act: act }; }
    function open(p) { return function () { go(p); }; }
    function themeNow() { var m = MODS.filter(function (x) { return x.id === st.theme; })[0]; return m || THEMES.filter(function (x) { return x.id === st.theme; })[0]; }
    function look() { var t = themeNow(); return t.theme ? Object.assign({}, BASE, modLook(t.theme)) : Object.assign({}, BASE, t); }
    function homeTiles() {
      var t = [T("Theme", themeNow().name, "graveyard", open("themes")), T("Mods", "Free, from the gallery", "mods", open("mods")), T("Wi-Fi", "Networks", "wifi", open("wifi")),
        T("Bluetooth", "Devices", "bluetooth", open("bluetooth")), T("Sound", "Volume", "sound", open("sound")), T("Display", "Screen", "display", open("display")),
        T("Settings", "Everything", "settings", open("settings")), T("About", "This device", "about", open("about")), T("Power", "Shut down", "updates", open("power"))];
      if (st.order) t.sort(function (a, b) { return st.order.indexOf(a.name) - st.order.indexOf(b.name); });
      return t;
    }
    var PAGES = {
      home: function () { return { tiles: homeTiles() }; },
      settings: function () { return { title: "Settings", up: "home", tiles: [
        T("Wi-Fi", "Networks", "wifi", open("wifi")), T("Bluetooth", "Devices", "bluetooth", open("bluetooth")), T("Sound", "Volume", "sound", open("sound")),
        T("Display", "Screen", "display", open("display")), T("Storage", "Space", "storage", open("storage")), T("Theme", themeNow().name, "graveyard", open("themes")),
        T("Text size", SIZES[st.size][1], "settings", nextSize), T("Mods", "Themes & more", "mods", open("mods")), T("Date & time", "Time zone", "clock", open("time")),
        T("About", "This device", "about", open("about")), T("Back", "", "hub", open("home"))] }; },
      power: function () { return { title: "Power", up: "home", tiles: [T("Shut down", "Safe off", "updates", shutDown), T("Restart", "", "updates", rise), T("Back", "", "hub", open("home"))] }; },
      themes: function () {
        var list = THEMES.map(function (t) { return [t.name, st.theme === t.id ? "in use" : "", function () { setTheme(t.id); }]; });
        MODS.forEach(function (m) { if (m.theme && st.modsHave.indexOf(m.id) >= 0) list.push([m.name, st.theme === m.id ? "in use  ·  mod" : "mod", function () { setTheme(m.id); }]); });
        return { title: "Themes", up: "settings", note: "Pick the colors the Hub wears. More come from the gallery: Settings > Mods.", rows: list };
      },
      mods: function () { return { title: "Mod gallery", up: "settings", note: "Free mods for Xombie OS. Enter shows more about one.",
        rows: MODS.map(function (m) { return [m.name, isOn(m) ? "on" : m.what, function () { st.mod = m; go("mod"); }]; }) }; },
      mod: function () {
        var m = st.mod, have = st.modsHave.indexOf(m.id) >= 0;
        return { title: m.name, up: "mods", note: m.about, rows: have ? [[isOn(m) ? "Switch off" : "Switch on", isOn(m) ? "on" : "off", function () {
          var was = isOn(m);
          if (m.boot) { st.bootMod = was ? null : m.boot; flash(was ? m.name + " is off" : m.name + " is on. Now press Boot it"); } else setTheme(was ? "teal" : m.id);
        }], ["Remove", "", function () { if (isOn(m)) { if (m.boot) st.bootMod = null; else setTheme("teal"); } st.modsHave.splice(st.modsHave.indexOf(m.id), 1); flash("Removed " + m.name); }]]
          : [["Install", "free", function () { st.modsHave.push(m.id); flash("Installed " + m.name + ". Switch it on!"); }]] };
      },
      wifi: function () {
        return { title: "Wi-Fi", up: "settings", note: st.wifi ? "Pick a network to join it." : "Wi-Fi is off.", rows: [["Wi-Fi", st.wifi ? "on" : "off", function () { st.wifi = !st.wifi; }]].concat(st.wifi ?
          [["Graveyard", "▂▄▆█"], ["Crypt 5G", "▂▄▆"], ["Mausoleum Guest", "▂▄"], ["Totally Not Haunted", "▂"]].map(function (n) {
            return [n[0], (st.net === n[0] ? "connected   " : "") + n[1], function () { st.net = n[0]; flash("Connected to " + n[0]); }]; }) : []) };
      },
      bluetooth: function () { return { title: "Bluetooth", up: "settings", note: "Pick a paired device to connect or disconnect it.", rows: [["Bluetooth", st.bt ? "on" : "off", function () { st.bt = !st.bt; }]].concat(st.bt ?
        [["Coffin Buds", st.buds ? "connected" : "paired", function () { st.buds = !st.buds; flash(st.buds ? "Connected to Coffin Buds" : "Disconnected"); }]] : []) }; },
      sound: function () { return { title: "Sound", up: "settings", rows: [["Volume", { meter: st.mute ? 0 : st.vol }], ["Louder", "+10%", function () { vol(10); }], ["Quieter", "-10%", function () { vol(-10); }],
        ["Mute", st.mute ? "on" : "off", function () { st.mute = !st.mute; }]] }; },
      display: function () { return { title: "Display", up: "settings", rows: [["Brightness", { meter: st.bright }], ["Brighter", "+20%", function () { bright(20); }], ["Dimmer", "-20%", function () { bright(-20); }],
        ["Theme", "choose", open("themes")], ["Text size", SIZES[st.size][1], nextSize]] }; },
      storage: function () { return { title: "Storage", up: "settings", note: "Clean up removes download leftovers, old update files and old logs.", rows: [["Card", { meter: st.cleaned ? 31 : 38 }], ["Used", st.cleaned ? "9.1 GB of 29.1 GB" : "11.2 GB of 29.1 GB"],
        ["Clean up", st.cleaned ? "nothing to clean" : "frees about 2.1 GB", function () { flash(st.cleaned ? "Already clean: nothing to remove" : "Cleaned up: 2.1 GB freed"); st.cleaned = true; }]] }; },
      time: function () { var z = ZONES.filter(function (x) { return x[0] === st.tz; })[0]; return { title: "Date & time", up: "settings", rows: [["Time", clock()], ["Time zone", z ? z[1] : "yours", open("zones")]] }; },
      zones: function () { return { title: "Time zone", up: "time", rows: ZONES.map(function (z) { return [z[1], z[0].split("/").pop().replace("_", " "), function () { st.tz = z[0]; go("time"); flash("Time zone: " + z[1]); }]; }) }; },
      about: function () { return { title: "About Xombie", up: "settings", rows: [["System", "Xombie OS" + (opt.version ? " " + opt.version : "")], ["Device", "HackberryPi Zero"], ["This one", "a demo in your browser"], ["Website", "xombie-os.pages.dev"]] }; }
    };
    function isOn(m) { return m.boot ? st.bootMod === m.boot : st.theme === m.id; }
    function vol(d) { st.mute = false; st.vol = Math.max(0, Math.min(100, st.vol + d)); }
    function bright(d) { st.bright = Math.max(10, Math.min(100, st.bright + d)); }
    function nextSize() { st.size = (st.size + 1) % SIZES.length; fit(); flash("Text size: " + SIZES[st.size][1]); }
    function setTheme(id) { st.theme = id; paint(); flash("Theme: " + themeNow().name); if (opt.onTheme) opt.onTheme(id); }

    /* ---- drawing ---- */
    function icon(name) { var i = el("div", "ic"), n = ICONS.indexOf(name); i.style.background = "url(" + A + "icons.webp) " + (100 * n / (ICONS.length - 1)) + "% 0 / " + ICONS.length * 100 + "% 100% no-repeat"; return i; }
    function clock(day) {
      var o = day ? { weekday: "short", month: "short", day: "numeric" } : { hour: "numeric", minute: "2-digit" }; if (st.tz) o.timeZone = st.tz;
      return new Date().toLocaleString("en-US", o).replace(day ? /,/g : "\u0000", "");
    }
    function paint() { var t = look(); ["accent", "top", "middle", "bottom", "tile", "edge", "lit", "row", "entry", "clock", "status", "dim"].forEach(function (k) { stage.style.setProperty("--" + k, t[k]); }); strip(t.decor); }
    function strip(kind) {
      clearInterval(ui.timer); ui.kind = kind; if (ui.canvas) ui.canvas.style.display = kind ? "block" : "none";
      if (!kind) return;
      var d = DRAW[kind];
      function frameOne() {
        var c = ui.canvas; if (!c || !c.isConnected) return;
        var w = c.clientWidth || 460, k = Math.min(3, Math.max(1, (frame.clientWidth / (stage.offsetWidth || 480)) * (window.devicePixelRatio || 1)));
        if (c.width !== Math.round(w * k)) { c.width = Math.round(w * k); c.height = Math.round(H * k); }
        var x = c.getContext("2d"); x.setTransform(k, 0, 0, k, 0, 0); x.clearRect(0, 0, w, H); d[1](x, w, step);
      }
      if (STILL) step = 40;
      ui.drawNow = frameOne; frameOne();
      if (!STILL) ui.timer = setInterval(function () { if (visible && !st.booting && !st.off && !document.hidden) { step++; frameOne(); } }, d[0]);
    }
    function fit() {
      var side = 720 / SIZES[st.size][0], k = frame.clientWidth / side; stage.style.width = stage.style.height = side + "px"; stage.style.transform = "scale(" + k + ")";
      if (ui.drawNow && ui.kind) ui.drawNow();
    }
    function status() {
      if (!ui.clock) return;
      ui.clock.textContent = clock(); ui.stat.textContent = clock(1) + "  ·  " + (st.wifi ? "▂▄▆█ " + st.net : "no Wi-Fi") + (st.bt ? "  ·  BT" : "") + "  ·  92%";
    }
    function hintText() {
      if (st.carry) return "MOVING: WASD to carry it  ·  Enter = drop  ·  Back = put it back";
      return st.page === "home" ? "WASD  ·  Enter open  ·  Space = Summon  ·  M move" : st.page === "summon" ? "Enter = open  ·  Up/Down = pick another  ·  Back = close" : "WASD move  ·  Enter open  ·  Back = back";
    }
    function flash(t) { clearTimeout(flashT); ui.flash = t; if (ui.hint) ui.hint.textContent = t; flashT = setTimeout(function () { ui.flash = ""; if (ui.hint) ui.hint.textContent = hintText(); }, 3000); }
    function addRow(box, r, i) {
      var d = el("div", "row"); if (r[3]) d.appendChild(icon(r[3])); d.appendChild(el("b", "", r[0]));
      if (r[1] && r[1].meter != null) { var m = el("div", "meter"), f = el("i"); f.style.width = r[1].meter + "%"; m.appendChild(f); d.appendChild(m); d.appendChild(el("span", "", r[1].meter + "%")); }
      else if (r[1]) d.appendChild(el("span", "", r[1]));
      d.onclick = function () { st.sel = i; act(); }; box.appendChild(d);
    }
    function render(keepScroll) {
      var old = ui.page && keepScroll ? ui.page.scrollTop : 0, p; stage.textContent = ""; stage.className = "stage" + (st.page === "quick" ? " quick" : ""); ui.input = null;
      if (st.page === "quick") {
        stage.appendChild(el("div", "qt", "Quick panel")); ui.canvas = ui.clock = null; clearInterval(ui.timer); p = el("div", "page"); ui.page = p;
        rows = [["Volume", { meter: st.mute ? 0 : st.vol }, function () { st.mute = !st.mute; }], ["Brightness", { meter: st.bright }, function () {}], ["Wi-Fi", st.wifi ? "on" : "off", function () { st.wifi = !st.wifi; }],
          ["Bluetooth", st.bt ? "on" : "off", function () { st.bt = !st.bt; }], ["Back to the Hub", "", open("home")]];
        rows.forEach(function (r, i) { addRow(p, r, i); }); stage.appendChild(p); ui.hint = el("div", "hint", "W/S pick  ·  A/D down/up  ·  Enter switch  ·  Back = close"); stage.appendChild(ui.hint); light(); return;
      }
      var h = el("div", "head"), r = el("div", "right"); h.appendChild(el("div", "word", "XOMBIE")); ui.clock = el("div", "clock"); ui.stat = el("div", "stat"); r.appendChild(ui.clock); r.appendChild(ui.stat); h.appendChild(r);
      stage.appendChild(h); ui.canvas = el("canvas"); stage.appendChild(ui.canvas); status();
      if (st.page === "summon") {
        stage.appendChild(el("div", "title", "Summon")); ui.input = el("input"); ui.input.type = "text"; ui.input.maxLength = 60; ui.input.autocomplete = "off"; ui.input.spellcheck = false; ui.input.setAttribute("autocapitalize", "off"); ui.input.setAttribute("aria-label", "Summon: type a setting or a theme");
        ui.input.oninput = function () { st.sel = 0; found(); }; stage.appendChild(ui.input); ui.note = el("div", "note"); stage.appendChild(ui.note); p = ui.page = el("div", "page"); stage.appendChild(p); found();
      } else {
        var d = PAGES[st.page](); if (d.title) stage.appendChild(el("div", "title", d.title)); if (d.note) stage.appendChild(el("div", "note", d.note));
        p = ui.page = el("div", "page");
        if (d.tiles) {
          rows = d.tiles; var g = el("div", "grid");
          rows.forEach(function (t, i) { var b = el("div", "tile"); b.appendChild(icon(t.icon)); b.appendChild(el("b", "", t.name)); if (t.sub) b.appendChild(el("span", "", t.sub)); b.onclick = function () { st.sel = i; act(); }; g.appendChild(b); }); p.appendChild(g);
        } else { rows = d.rows; rows.forEach(function (x, i) { addRow(p, x, i); }); }
        stage.appendChild(p);
      }
      ui.hint = el("div", "hint", ui.flash || hintText()); stage.appendChild(ui.hint); p.scrollTop = old; light(); strip(look().decor);
    }
    function items() { return ui.page ? (ui.page.querySelector(".grid") || ui.page).children : []; }
    function light() {
      st.sel = Math.max(0, Math.min(st.sel, rows.length - 1)); dark.style.opacity = (100 - st.bright) / 130;
      Array.prototype.forEach.call(items(), function (n, i) {
        n.classList.toggle("on", i === st.sel); n.classList.toggle("carry", i === st.sel && !!st.carry);
        if (i === st.sel) { var t = n.offsetTop - ui.page.offsetTop, b = t + n.offsetHeight; if (t < ui.page.scrollTop + 4) ui.page.scrollTop = t - 4; else if (b > ui.page.scrollTop + ui.page.clientHeight - 4) ui.page.scrollTop = b - ui.page.clientHeight + 4; }
      });
    }
    function go(p, sel) { if (st.page !== "summon" && st.page !== "quick") last[st.page] = st.sel; st.page = p; st.sel = sel != null ? sel : p === "home" || p === "settings" ? last[p] || 0 : 0; st.carry = null; render(); }
    function act() {
      var r = rows[st.sel]; if (!r) return;
      if (st.carry) { drop(); return; }
      var p = st.page, f = r.act || r[2]; if (st.page === "summon") { summoned(r); return; }
      if (f) f(); if (st.page === p && !st.booting && !st.off) render(true);
    }

    /* ---- Summon ---- */
    function index() {
      var out = [], seen = {};
      function add(name, right, ic, fn, words) { if (!seen[plain(name)]) { seen[plain(name)] = 1; out.push({ name: name, right: right, icon: ic, fn: fn, words: words || WORDS[name] || "" }); } }
      homeTiles().concat(PAGES.settings().tiles).forEach(function (t) { if (t.name !== "Back" && t.name !== "Settings") add(t.name, "setting", t.icon, t.act); });
      add("Settings", "setting", "settings", open("settings")); add("Time zone", "setting", "clock", open("zones")); add("Quick panel", "panel", "hub", quick);
      add("Shut down", "power", "updates", function () { go("power", 0); }); add("Restart", "power", "updates", function () { go("power", 1); });
      THEMES.forEach(function (t) { add(t.name, "theme", "graveyard", function () { setTheme(t.id); }, "theme color colour"); });
      MODS.forEach(function (m) { add(m.name, "mod", "mods", function () { st.mod = m; go("mod"); }, "mod gallery"); });
      return out;
    }
    function found() {
      var q = ui.input.value, all = index(), hits;
      if (plain(q)) hits = all.map(function (i) { return [score(q, i.name, i.words), i]; }).filter(function (x) { return x[0]; }).sort(function (a, b) { return b[0] - a[0] || a[1].name.length - b[1].name.length; }).slice(0, 12).map(function (x) { return x[1]; });
      else hits = st.used.map(function (n) { return all.filter(function (i) { return i.name === n; })[0]; }).filter(Boolean);
      ui.note.textContent = plain(q) ? (hits.length ? "" : "Nothing by that name rests here.") : hits.length ? "Last summoned" : "Try  wifi   bright   theme   witch"; ui.note.style.minHeight = "16px";
      ui.page.textContent = ""; rows = hits.map(function (i) { return [i.name, i.right, i.fn, i.icon]; }); rows.forEach(function (r, i) { addRow(ui.page, r, i); }); light();
    }
    function summoned(r) { st.used = [r[0]].concat(st.used.filter(function (n) { return n !== r[0]; })).slice(0, 6); st.page = st.from; st.sel = last[st.from] || 0; render(); stage.focus({ preventScroll: true }); r[2](); if (!st.booting && !st.off) render(true); }
    function summon(text) { if (st.booting || st.off) wake(); st.from = st.page === "settings" || st.page === "power" ? st.page : "home"; go("summon"); ui.input.value = text || ""; if (text) found(); ui.input.focus({ preventScroll: true }); }
    function quick() { st.back = st.page === "summon" || st.page === "quick" ? "home" : st.page; go("quick"); stage.focus({ preventScroll: true }); }

    /* ---- power and boot ---- */
    function shutDown() { st.off = true; boot.textContent = ""; boot.appendChild(el("div", "", "Resting in peace.\u00a0 Press any key to rise.")); boot.style.display = "flex"; }
    function wake() { clearTimeout(ui.bootT); st.booting = st.off = false; boot.style.display = "none"; boot.textContent = ""; if (ui.blob) { URL.revokeObjectURL(ui.blob); ui.blob = null; } go("home", 0); }
    function rise(once) {
      once = typeof once === "string" ? once : "";
      if (st.booting) return;
      st.off = false; st.booting = true; var run = ui.run = (ui.run || 0) + 1, clip = once || st.bootMod || themeNow().clip || "boot-" + (THEMES.some(function (t) { return t.id === st.theme; }) ? st.theme : "teal");
      boot.textContent = ""; boot.appendChild(el("div", "", "Digging...")); boot.style.display = "flex"; stage.focus({ preventScroll: true });
      function done(src, ms) { var i = el("img"); i.alt = "Xombie OS boot animation"; i.onload = function () { if (ui.run !== run || !st.booting) return; clearTimeout(ui.bootT); ui.bootT = setTimeout(wake, ms); }; i.onerror = function () { if (st.booting) wake(); }; i.src = src; boot.textContent = ""; boot.appendChild(i); }
      if (STILL) { done(opt.clips + clip + "-still.webp", 4000); return; }
      fetch(opt.clips + clip + ".webp").then(function (r) { if (!r.ok) throw 0; return r.blob(); }).then(function (b) { if (ui.run !== run || !st.booting) return; ui.blob = URL.createObjectURL(b); done(ui.blob, 9400); }).catch(function () { if (ui.run === run && st.booting) { wake(); flash("Couldn't load the boot animation"); } });
    }

    /* ---- moving tiles ---- */
    function pick() { st.carry = homeTiles().map(function (t) { return t.name; }); st.home = { order: st.order, sel: st.sel }; st.order = st.carry.slice(); render(); }
    function drop() { st.carry = null; render(); flash("Dropped"); }
    function carry(d) { var n = st.order, to = st.sel + d; if (to < 0 || to >= n.length) return; var x = n.splice(st.sel, 1)[0]; n.splice(to, 0, x); st.sel = to; render(true); }

    /* ---- keys ---- */
    function move(dx, dy) {
      if (st.page === "quick" && dx) { if (st.sel === 0) vol(5 * dx); if (st.sel === 1) bright(5 * dx); render(true); return; }
      var tiles = rows[0] && rows[0].act, d = tiles ? dx + 3 * dy : dy; if (!d) return;
      if (st.carry) { carry(d); return; }
      var to = st.sel + d; if (to >= 0 && to < rows.length) st.sel = to; else if (tiles && dy > 0 && Math.floor(st.sel / 3) < Math.floor((rows.length - 1) / 3)) st.sel = rows.length - 1;
      light();
    }
    function back() {
      if (st.carry) { st.order = st.home.order; st.sel = st.home.sel; st.carry = null; render(); return; }
      if (st.page === "summon") { st.page = st.from; st.sel = last[st.from] || 0; render(); stage.focus({ preventScroll: true }); return; }
      if (st.page === "quick") { go(st.back || "home"); return; }
      var up = st.page !== "home" && PAGES[st.page]().up; if (up) go(up);
    }
    function press(k) {
      if (st.booting || st.off) { var was = st.off; wake(); if (was) rise(); return true; }
      var typing = st.page === "summon", c = k.length === 1 ? k.toLowerCase() : k;
      if (c === "ArrowDown" || (!typing && c === "s")) { move(0, 1); return true; }
      if (c === "ArrowUp" || (!typing && c === "w")) { move(0, -1); return true; }
      if (c === "Enter" || (!typing && c === "e")) { act(); return true; }
      if (c === "Escape" || (c === "Backspace" && (!typing || !ui.input.value))) { back(); return true; }
      if (c === "CapsLock") { if (callT) { clearTimeout(callT); callT = 0; if (st.page === "quick") go("home"); else quick(); } else callT = setTimeout(function () { callT = 0; act(); }, 350); return true; }
      if (typing) return false;
      if (c === "ArrowLeft" || c === "a") { move(-1, 0); return true; }
      if (c === "ArrowRight" || c === "d") { move(1, 0); return true; }
      if (st.carry) return c === " ";
      if (c === " ") { if (st.page === "quick") act(); else summon(); return true; }
      if (c === "m" && st.page === "home") { pick(); return true; }
      if (c === "q") { back(); return true; }
      return false;
    }
    root.addEventListener("keydown", function (e) { if (e.ctrlKey || e.metaKey || e.altKey || e.isComposing) return; api.touched = true; if (e.repeat && !/Arrow|^[wasd]$|Backspace/i.test(e.key)) { if (st.page !== "summon") e.preventDefault(); return; } if (press(e.key)) e.preventDefault(); });
    frame.addEventListener("mousedown", function (e) { api.touched = true; if (e.target !== ui.input) { e.preventDefault(); if (st.page !== "summon") stage.focus({ preventScroll: true }); } });
    boot.onclick = function () { press("Enter"); };

    var api = { press: function (k) { api.touched = true; if (k === "quick") { if (st.booting || st.off) wake(); if (st.page === "quick") go("home"); else quick(); return; } if (st.page !== "summon") stage.focus({ preventScroll: true }); press(k); },
      theme: function (id) { api.touched = true; if (st.booting || st.off) wake(); if (MODS.some(function (m) { return m.id === id; }) && st.modsHave.indexOf(id) < 0) st.modsHave.push(id); st.bootMod = null; setTheme(id); if (st.page !== "home") go("home"); else render(true); },
      boot: function (clip) { api.touched = true; if (st.booting) wake(); rise(clip); },
      summon: function (text) { api.touched = true; clearInterval(ui.type); summon(""); var i = 0; ui.type = setInterval(function () { if (st.page !== "summon" || i >= text.length) { clearInterval(ui.type); return; } ui.input.value += text[i++]; st.sel = 0; found(); }, 170); },
      themes: THEMES.map(function (t) { return { id: t.id, name: t.name, accent: t.accent, bg: t.middle || BASE.middle }; }).concat(MODS.filter(function (m) { return m.theme; }).map(function (m) { return { id: m.id, name: m.name, accent: m.theme.accent, bg: m.theme.middle, mod: true }; })),
      state: st };
    paint(); render(); fit();
    if (window.ResizeObserver) new ResizeObserver(fit).observe(frame); else window.addEventListener("resize", fit);
    if (window.IntersectionObserver) new IntersectionObserver(function (e) { visible = e[0].isIntersecting; }).observe(frame);
    setInterval(status, 5000);
    return api;
  };
})();
