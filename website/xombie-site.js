/* Xombie OS website: keeps the download links, version, file sizes and the download counter
 * in step with the newest GitHub release. Loaded from the GitHub repo through jsDelivr, so
 * changes to this file go live without redeploying the site.
 *
 * GitHub allows 60 API calls an hour per visitor, so the answer is cached in the browser for
 * 10 minutes, and the last good answer is reused if GitHub says no. */
(function () {
  var REPO = "Xombi3/xombie-os";
  var KEY = "xombie-releases-v3", FRESH = 10 * 60 * 1000;
  var DL = /github\.com\/Xombi3\/xombie-os\/releases\/download\/v?([^/]+)\/([^/?#]+)/i;

  function load() {
    try { return JSON.parse(localStorage.getItem(KEY) || "null"); } catch (e) { return null; }
  }
  function save(list) {
    try { localStorage.setItem(KEY, JSON.stringify({t: Date.now(), list: list})); } catch (e) {}
  }
  function slim(list) {      // keep only what the page uses, so the cache stays small
    return list.map(function (r) {
      return {tag_name: r.tag_name, html_url: r.html_url, draft: r.draft, prerelease: r.prerelease,
              body: (r.body || "").slice(0, 3000),
              created_at: r.created_at, assets: (r.assets || []).map(function (a) {
                return {name: a.name, size: a.size, download_count: a.download_count,
                        digest: a.digest || "", browser_download_url: a.browser_download_url};
              })};
    });
  }
  function human(bytes) {
    return bytes >= 1e9 ? (bytes / 1e9).toFixed(2) + " GB" : (bytes / 1e6).toFixed(1) + " MB";
  }
  function textNodes(root) {
    var out = [], w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
      acceptNode: function (n) {
        var p = n.parentNode && n.parentNode.nodeName;
        return p === "SCRIPT" || p === "STYLE" ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT;
      }
    });
    while (w.nextNode()) out.push(w.currentNode);
    return out;
  }

  function counter(list) {
    var t = document.getElementById("xcountn"), p = document.getElementById("xcount");
    if (!t || !p) return;
    var n = 0;
    list.forEach(function (r) {
      (r.assets || []).forEach(function (a) { if (!/\.txt$/i.test(a.name)) n += a.download_count || 0; });
    });
    t.textContent = n.toLocaleString("en-US") + (n === 1 ? " SOUL" : " SOULS") + " INFECTED";
    p.style.visibility = "visible";
  }

  function latest(list) {
    var rel = list.filter(function (r) { return !r.draft && !r.prerelease; })
                  .sort(function (a, b) { return a.created_at < b.created_at ? 1 : -1; })[0];
    if (!rel) return;
    var version = (rel.tag_name || "").replace(/^v/i, "");
    var assets = rel.assets || [];
    var pick = function (re) { return assets.filter(function (a) { return re.test(a.name); })[0]; };
    var img = pick(/\.img\.xz$/i), upd = pick(/^xombie-update.*\.tar\.gz$/i), sums = pick(/sha256/i);

    // "NEW IN x.y" box: filled from the release notes' first bullet points
    notes(version, rel.body || "");

    var oldVersion = null;
    document.querySelectorAll("a[href]").forEach(function (a) {
      var m = a.href.match(DL);
      if (!m) return;
      oldVersion = oldVersion || m[1];
      var name = m[2], to = null;
      if (/\.img\.xz$/i.test(name)) to = img;
      else if (/xombie-update/i.test(name)) to = upd;
      else if (/sha256/i.test(name)) to = sums;
      a.href = to ? to.browser_download_url : rel.html_url;
    });
    checksum(img);
    if (!oldVersion || oldVersion === version) return;
    var verRe = new RegExp("(^|[^\\d.])(v?)" + oldVersion.replace(/\./g, "\\.") + "(?![\\d.]*\\d)(?!\\s+or newer)", "g");   // "1.3 or newer" is a minimum, not the latest
    textNodes(document.body).forEach(function (n) {
      var t = n.nodeValue, orig = t;
      if (/NEW IN/i.test(t)) return;                     // handled by notes()
      t = t.replace(verRe, function (_m, pre, v) { return pre + v + version; });
      if (img && /img\.xz/i.test(t) && !/microSD/i.test(t)) t = t.replace(/\d+(\.\d+)?\s?GB/i, human(img.size));
      if (upd && /update file/i.test(t)) t = t.replace(/\d+(\.\d+)?\s?MB/i, human(upd.size));
      if (t !== orig) n.nodeValue = t;
    });
  }

  // The checksum line under the install steps. The page's own copy is fixed text from an old
  // release, so show the real one for the latest image (GitHub reports it), with a plain label,
  // or hide the line when it isn't known.
  function checksum(img) {
    var line = null;
    document.querySelectorAll("p").forEach(function (p) {
      if (!line && /^\s*SHA-256/.test(p.textContent)) line = p;
    });
    if (!line) return;
    var hash = img && /^sha256:[0-9a-f]{64}$/.test(img.digest || "") ? img.digest.slice(7) : "";
    if (!hash) { line.style.display = "none"; return; }
    line.style.display = "";
    line.textContent = "";
    var label = document.createElement("span");
    label.style.cssText = "display: block; color: #e9e4f5; word-break: normal; margin-bottom: 6px";
    label.textContent = "Optional: check your download arrived intact. The SHA-256 of " + img.name + " should be:";
    line.appendChild(label);
    line.appendChild(document.createTextNode(hash));
  }

  function notes(version, body) {
    var head = null;
    document.querySelectorAll("span").forEach(function (sp) {
      if (!head && /^NEW IN [\d.]+$/.test(sp.textContent.trim())) head = sp;
    });
    if (!head) return;
    var lines = body.split(/\r?\n/).filter(function (l) { return /^\s*[-*] /.test(l); }).slice(0, 3)
      .map(function (l) {
        l = l.replace(/^\s*[-*] /, "").trim();
        var bold = l.match(/^\*\*(.+?)\*\*\s*(.*)$/);
        var clean = function (x) { return x.replace(/\*\*|`/g, "").trim(); };
        var first = function (x) { var m = clean(x).match(/^(.+?[.!])(\s|$)/); return m ? m[1] : clean(x); };
        var out = bold ? clean(bold[1]) : first(l);
        if (bold && bold[2]) {
          var more = first(bold[2]);
          if ((out + " " + more).length <= 140) out += " " + more;
        }
        if (out.length > 140) out = out.slice(0, 140).replace(/\s+\S*$/, "") + "...";
        return out;
      });
    if (!lines.length) return;
    head.textContent = "NEW IN " + version;
    var box = head.parentNode, sib;
    while ((sib = head.nextSibling)) box.removeChild(sib);
    lines.forEach(function (t) {
      var sp = document.createElement("span");
      sp.textContent = "> " + t;
      box.appendChild(sp);
    });
  }

  function apply(list) { counter(list); latest(list); }

  var cached = load();
  if (cached && cached.list && Date.now() - cached.t < FRESH) { apply(cached.list); return; }
  fetch("https://api.github.com/repos/" + REPO + "/releases?per_page=100",
        {headers: {Accept: "application/vnd.github+json"}})
    .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(function (list) { list = slim(list); save(list); apply(list); })
    .catch(function () { if (cached && cached.list) apply(cached.list); });
})();

/* ---- Merch: live from the Fourthwall shop (Storefront API; this token is a public, read-only one) ---- */
(function () {
  var TOKEN = "ptkn_f1755532-29f8-41c3-8a70-3bc6983479b1";
  var API = "https://storefront-api.fourthwall.com/v1";
  var KEY = "xombie-merch-v1", FRESH = 10 * 60 * 1000;
  var PS = "'Press Start 2P', monospace";

  function el(tag, css, text) {
    var e = document.createElement(tag);
    if (css) e.style.cssText = css;
    if (text != null) e.textContent = text;
    return e;
  }

  function render(data) {
    if (!data || !data.products || !data.products.length || document.getElementById("merch")) return;
    var shop = "https://" + data.domain;
    // Clothes lead: tee, hoodie, then hats, then everything else (stickers...). The shop lists
    // newest first; inside each group the older product comes first.
    function rank(p) {
      var n = (p.name || "").toLowerCase();
      return /\b(tee|t-shirt|shirt)\b/.test(n) ? 0 : /hoodie|sweatshirt/.test(n) ? 1 : /\b(hat|cap|beanie)\b/.test(n) ? 2 : 3;
    }
    data.products = data.products.map(function (p, i) { return { p: p, i: i }; })
      .sort(function (a, b) { return rank(a.p) - rank(b.p) || b.i - a.i; })
      .map(function (x) { return x.p; });
    var before = document.getElementById("download");
    if (!before) return;

    var sec = el("section", "max-width: 1200px; margin: 0 auto; padding: 0 32px 88px; display: flex; flex-direction: column; gap: 32px");
    sec.id = "merch";
    sec.appendChild(el("h2", "margin: 0; font-family: " + PS + "; font-size: clamp(20px, 3.4vw, 32px); line-height: 1.4; color: #8cff5a; text-shadow: 4px 4px 0 #5b2a86", "WEAR THE GRAVE"));
    sec.appendChild(el("p", "margin: 0; font-size: 26px; color: #e9e4f5; max-width: 720px", "Official Xombie OS merch. Printed to order, shipped worldwide."));

    var grid = el("div", "display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 32px");
    data.products.forEach(function (p) {
      var url = shop + "/products/" + p.slug;
      var card = el("a", "display: flex; flex-direction: column; text-decoration: none; color: #e9e4f5; background: #150f22; border: 4px solid #e9e4f5; box-shadow: 8px 8px 0 #5b2a86");
      card.href = url; card.target = "_blank"; card.rel = "noopener";
      card.className = "xbtn";
      var img = el("img", "display: block; width: 100%; aspect-ratio: 3 / 4; object-fit: cover; background: #0d0a14; border-bottom: 4px solid #e9e4f5");
      img.loading = "lazy"; img.alt = p.name + " (back print)";
      img.src = p.back || p.front; 
      if (p.front && p.back) {
        card.addEventListener("mouseenter", function () { img.src = p.front; });
        card.addEventListener("mouseleave", function () { img.src = p.back; });
      }
      var body = el("div", "display: flex; flex-direction: column; gap: 14px; padding: 20px");
      body.appendChild(el("div", "font-family: " + PS + "; font-size: 14px; line-height: 1.5; color: #8cff5a", p.name.toUpperCase()));
      var row = el("div", "display: flex; align-items: center; justify-content: space-between; gap: 12px");
      row.appendChild(el("span", "font-size: 30px; color: #e9e4f5", "$" + Number(p.price).toFixed(2)));
      row.appendChild(el("span", "padding: 10px 14px; background: #8cff5a; color: #0d0a14; font-family: " + PS + "; font-size: 12px; border: 4px solid #0d0a14", "GET IT >"));
      body.appendChild(row);
      card.appendChild(img); card.appendChild(body);
      grid.appendChild(card);
    });
    sec.appendChild(grid);

    var all = el("a", "align-self: flex-start; display: inline-block; padding: 18px 26px; background: transparent; color: #e9e4f5; text-decoration: none; font-family: " + PS + "; font-size: 14px; border: 4px solid #e9e4f5; box-shadow: 6px 6px 0 #5b2a86", "\u25B6 VISIT THE MERCH SHOP");
    all.href = shop; all.target = "_blank"; all.rel = "noopener"; all.className = "xbtn";
    sec.appendChild(all);
    before.parentNode.insertBefore(sec, before);

    // a Merch link in the top menu, before Download
    var nav = document.querySelector("header nav");
    if (nav && !nav.querySelector('a[href="#merch"]')) {
      var link = el("a", "text-decoration: none; color: #e9e4f5", "Merch");
      link.href = "#merch";
      var dl = nav.querySelector('a[href="#download"]');
      nav.insertBefore(link, dl || null);
    }
  }

  function slim(shop, list) {
    return { domain: shop.publicDomain, products: (list || []).filter(function (p) { return p.state && p.state.type ? p.state.type === "AVAILABLE" : true; }).map(function (p) {
      var prices = (p.variants || []).map(function (v) { return v.unitPrice && v.unitPrice.value; }).filter(Boolean);
      var im = p.images || [];
      return { name: p.name, slug: p.slug, price: prices.length ? Math.min.apply(null, prices) : 0,
               front: im[0] && (im[0].transformedUrl || im[0].url), back: im[1] && (im[1].transformedUrl || im[1].url) };
    }) };
  }

  var cached = null;
  try { cached = JSON.parse(localStorage.getItem(KEY) || "null"); } catch (e) {}
  if (cached && cached.d && Date.now() - cached.t < FRESH) { render(cached.d); return; }
  var q = "?storefront_token=" + TOKEN;
  Promise.all([
    fetch(API + "/shop" + q).then(function (r) { if (!r.ok) throw 0; return r.json(); }),
    fetch(API + "/collections/all/products" + q).then(function (r) { if (!r.ok) throw 0; return r.json(); })
  ]).then(function (res) {
    var d = slim(res[0], res[1].results);
    try { localStorage.setItem(KEY, JSON.stringify({ t: Date.now(), d: d })); } catch (e) {}
    render(d);
  }).catch(function () { if (cached && cached.d) render(cached.d); });
})();

/* ---- Gallery: Xombie's own screens (files in docs/screenshots; .webp ones move) ---- */
(function () {
  var after = document.getElementById("screens");
  if (!after || document.getElementById("gallery")) return;
  // Fixed to the commit that has the pictures, so they never lag. Change it when pictures change.
  var BASE = "https://cdn.jsdelivr.net/gh/Xombi3/xombie-os@82df5cfbed/docs/screenshots/";
  var PS = "'Press Start 2P', monospace";
  var GROUPS = [
    [null, null, [
      ["hub.png", "The Hub", "Every app is a tile. Press M to move them around."],
      ["summon.png", "Summon", "New in 4.0. Press Space, type a few letters, press Enter."],
      ["quick-panel.png", "Quick panel", "Tap the Call key twice, anywhere, even inside an app."],
      ["mod-gallery.png", "Mod gallery", "Free mods, installed right on the device."],
      ["power-update.png", "Update, then sleep", "Installs a waiting update and shuts down. Walk away."],
      ["ghost-analyzer.png", "Ghost Analyzer", "Something is here. Probably your router."],
      ["zombie.png", "Zombie", "An ASCII graveyard pet. Feed it."]
    ]],
    ["PICK YOUR GRAVEYARD", "Themes and mods recolor the whole Hub. Some of them move.", [
      ["theme-newyear.webp", "New Year", "Fireworks over your tiles. New in 3.7."],
      ["theme-christmas.webp", "Christmas Lights", "A string of bulbs that change color."],
      ["theme-witching.webp", "Witching Hour", "Bats crossing the moon."],
      ["theme-candles.webp", "Candlelight Vigil", "Candles that flicker."],
      ["hub-moonlight.png", "Moonlight", "Cold blue, with your own apps pinned."],
      ["hub-blood-moon.png", "Blood Moon mod", "From the gallery. Comes with a fortune teller."],
      ["hub-frostbite.png", "Frostbite mod", "From the gallery. Snow falls on your tiles."],
      ["mod-mr-bones.webp", "Mr. Bones mod", "From the gallery. A boot screen with a skeleton who waves, then goes back in his hole."]
    ]],
    ["EVERY THEME RISES", "Each theme has its own boot screen. Read the gravestones.", [
      ["boot-teal.webp", "Teal Crypt", "The original graveyard."],
      ["boot-newyear.webp", "New Year", "2026 gets a gravestone."],
      ["boot-christmas.webp", "Christmas Lights", "Snow, presents and a hat on the stone."],
      ["boot-witching.webp", "Witching Hour", "Something is bubbling."],
      ["boot-candles.webp", "Candlelight Vigil", "Someone lit a candle for you."],
      ["boot-moonlight.webp", "Moonlight", "The owl is watching."],
      ["boot-dusk.webp", "Dusk", "The crows are going home."]
    ]]
  ];
  var still = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
  function el(tag, css, text) {
    var e = document.createElement(tag);
    if (css) e.style.cssText = css;
    if (text != null) e.textContent = text;
    return e;
  }
  var sec = el("section", "max-width: 1200px; margin: 0 auto; padding: 0 32px 88px; display: flex; flex-direction: column; gap: 32px");
  sec.id = "gallery";
  sec.appendChild(el("h2", "margin: 0; font-family: " + PS + "; font-size: clamp(20px, 3.4vw, 32px); line-height: 1.4; color: #8cff5a; text-shadow: 4px 4px 0 #5b2a86", "SEEN ON THE SCREEN"));
  sec.appendChild(el("p", "margin: 0; font-size: 26px; color: #e9e4f5; max-width: 720px", "These are Xombie OS's own screens. Some were captured on a HackberryPi Zero, the newer ones by running the same code on a PC."));
  GROUPS.forEach(function (g) {
    if (g[0]) {
      var head = el("div", "display: flex; flex-direction: column; gap: 12px; margin-top: 24px");
      head.appendChild(el("h3", "margin: 0; font-family: " + PS + "; font-weight: normal; font-size: clamp(14px, 2.2vw, 20px); line-height: 1.5; color: #ffd24a", g[0]));
      head.appendChild(el("p", "margin: 0; font-size: 24px; line-height: 1.25; color: #e9e4f5", g[1]));
      sec.appendChild(head);
    }
    // three across on a computer, two on a phone
    var grid = el("div", "display: grid; grid-template-columns: repeat(auto-fill, minmax(min(calc(50% - 14px), 300px), 1fr)); gap: clamp(14px, 3vw, 28px)");
    g[2].forEach(function (s) {
      var file = still ? s[0].replace(/\.webp$/, "-still.webp") : s[0];
      var card = el("a", "display: flex; flex-direction: column; min-width: 0; text-decoration: none; color: #e9e4f5; background: #150f22; border: 4px solid #e9e4f5; box-shadow: 8px 8px 0 #5b2a86");
      card.href = BASE + file; card.target = "_blank"; card.rel = "noopener"; card.className = "xbtn";
      var img = el("img", "display: block; width: 100%; aspect-ratio: 1 / 1; object-fit: cover; background: #0d0a14; border-bottom: 4px solid #e9e4f5");
      img.loading = "lazy"; img.alt = s[1] + (g[0] === "EVERY THEME RISES" ? " boot screen" : " screen"); img.src = BASE + file;
      var body = el("div", "display: flex; flex-direction: column; gap: 8px; padding: clamp(10px, 2.4vw, 16px)");
      body.appendChild(el("div", "font-family: " + PS + "; font-size: clamp(8px, 2.3vw, 12px); line-height: 1.5; color: #8cff5a", s[1].toUpperCase()));
      body.appendChild(el("div", "font-size: clamp(18px, 4.6vw, 22px); line-height: 1.2", s[2]));
      card.appendChild(img); card.appendChild(body);
      grid.appendChild(card);
    });
    sec.appendChild(grid);
  });
  after.parentNode.insertBefore(sec, after.nextSibling);
})();

/* ---- Store apps on the HackberryPi: the list in docs/apps.json, tried on a real device ---- */
(function () {
  var after = document.getElementById("gallery") || document.getElementById("screens");
  if (!after || document.getElementById("apps")) return;
  var PS = "'Press Start 2P', monospace";
  var GROUPS = [["runs", "RUNS", "#8cff5a"], ["hardware", "RUNS, NEEDS EXTRA HARDWARE", "#ffd24a"],
                ["not-yet", "NOT YET", "#ff7a7a"]];
  function el(tag, css, text) {
    var e = document.createElement(tag);
    if (css) e.style.cssText = css;
    if (text != null) e.textContent = text;
    return e;
  }
  function get(url) {
    return fetch(url).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); });
  }
  // GitHub itself is minutes behind at most; jsDelivr can lag for hours, so it is only the backup
  get("https://raw.githubusercontent.com/Xombi3/xombie-os/main/docs/apps.json")
    .catch(function () { return get("https://cdn.jsdelivr.net/gh/Xombi3/xombie-os@main/docs/apps.json"); })
    .then(function (d) {
      var sec = el("section", "max-width: 1200px; margin: 0 auto; padding: 0 32px 88px; display: flex; flex-direction: column; gap: 32px");
      sec.id = "apps";
      sec.appendChild(el("h2", "margin: 0; font-family: " + PS + "; font-size: clamp(20px, 3.4vw, 32px); line-height: 1.4; color: #8cff5a; text-shadow: 4px 4px 0 #5b2a86", "WORKS ON HACKBERRYPI"));
      sec.appendChild(el("p", "margin: 0; font-size: 26px; color: #e9e4f5; max-width: 760px",
        "The Store doesn't say which apps run on a HackberryPi, so we try them on a real one. \"Runs\" means the app opens and draws on the screen, not that every feature was tested."));
      GROUPS.forEach(function (g) {
        var apps = d.apps.filter(function (a) { return a.status === g[0]; })
          .sort(function (a, b) { return a.name.toLowerCase() < b.name.toLowerCase() ? -1 : 1; });
        if (!apps.length) return;
        var box = el("div", "border: 4px solid #e9e4f5; box-shadow: 8px 8px 0 #5b2a86; background: #150f22; padding: 24px; display: flex; flex-direction: column; gap: 18px");
        box.appendChild(el("h3", "margin: 0; font-family: " + PS + "; font-size: 14px; line-height: 1.6; font-weight: normal; color: " + g[2], g[1] + " (" + apps.length + ")"));
        var grid = el("div", "display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 300px), 1fr)); gap: 16px 32px");
        apps.forEach(function (a) {
          var item = el("div", "display: flex; flex-direction: column; gap: 2px; min-width: 0");
          item.appendChild(el("div", "font-size: 26px; line-height: 1.2; color: " + g[2], a.name));
          item.appendChild(el("div", "font-size: 20px; line-height: 1.25; color: #e9e4f5", a.note));
          grid.appendChild(item);
        });
        box.appendChild(grid);
        sec.appendChild(box);
      });
      var foot = el("p", "margin: 0; font-size: 22px; color: #e9e4f5", "Tested on " + d.tested_on + ". Updated " + d.updated + ". Tried one that isn't here? ");
      var link = el("a", "color: #8cff5a", "Tell us how it went");
      link.href = d.report; link.target = "_blank"; link.rel = "noopener";
      foot.appendChild(link);
      sec.appendChild(foot);
      after.parentNode.insertBefore(sec, after.nextSibling);
    }).catch(function () { /* no list, no section */ });
})();
