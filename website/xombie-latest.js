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
                        browser_download_url: a.browser_download_url};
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
    if (!oldVersion || oldVersion === version) return;
    var verRe = new RegExp("(^|[^\\d.])(v?)" + oldVersion.replace(/\./g, "\\.") + "(?![\\d.]*\\d)", "g");
    textNodes(document.body).forEach(function (n) {
      var t = n.nodeValue, orig = t;
      if (/NEW IN/i.test(t)) return;                     // handled by notes()
      t = t.replace(verRe, function (_m, pre, v) { return pre + v + version; });
      if (img && /img\.xz/i.test(t)) t = t.replace(/\d+(\.\d+)?\s?GB/i, human(img.size));
      if (upd && /update file/i.test(t)) t = t.replace(/\d+(\.\d+)?\s?MB/i, human(upd.size));
      if (t !== orig) n.nodeValue = t;
    });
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
