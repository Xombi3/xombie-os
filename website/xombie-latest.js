/* Xombie OS website: keep the download links, version and sizes pointing at the newest GitHub release.
 * Add once before </body>:   <script src="/xombie-latest.js" defer></script>
 * After that, publishing a new release on GitHub updates the site by itself; no redeploy needed.
 * If GitHub can't be reached, the page simply keeps the links it was built with. */
(function () {
  var REPO = "Xombi3/xombie-os";
  var DL = /github\.com\/Xombi3\/xombie-os\/releases\/download\/v?([^/]+)\/([^/?#]+)/i;

  function human(bytes) {
    if (bytes >= 1e9) return (bytes / 1e9).toFixed(2) + " GB";
    return (bytes / 1e6).toFixed(1) + " MB";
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

  fetch("https://api.github.com/repos/" + REPO + "/releases/latest", {headers: {Accept: "application/vnd.github+json"}})
    .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(function (rel) {
      var version = (rel.tag_name || "").replace(/^v/i, "");
      if (!version) return;
      var assets = rel.assets || [];
      var img = assets.filter(function (a) { return /\.img\.xz$/i.test(a.name); })[0];
      var upd = assets.filter(function (a) { return /^xombie-update.*\.tar\.gz$/i.test(a.name); })[0];
      var sums = assets.filter(function (a) { return /sha256/i.test(a.name); })[0];

      // 1. download links
      var oldVersion = null;
      document.querySelectorAll("a[href]").forEach(function (a) {
        var m = a.href.match(DL);
        if (!m) return;
        oldVersion = oldVersion || m[1];
        var name = m[2], pick = null;
        if (/\.img\.xz$/i.test(name)) pick = img;
        else if (/xombie-update/i.test(name)) pick = upd;
        else if (/sha256/i.test(name)) pick = sums;
        if (pick) a.href = pick.browser_download_url;
        else a.href = rel.html_url;
      });
      if (!oldVersion || oldVersion === version) return;

      // 2. version numbers and file sizes in the page text
      var esc = oldVersion.replace(/\./g, "\\.");
      var verRe = new RegExp("(^|[^\\d.])(v?)" + esc + "(?![\\d.]*\\d)", "g");
      textNodes(document.body).forEach(function (n) {
        var t = n.nodeValue, orig = t;
        if (/NEW IN/i.test(t)) return;                   // older release notes stay as they are
        t = t.replace(verRe, function (_m, pre, v) { return pre + v + version; });
        if (img && /img\.xz/i.test(t)) t = t.replace(/\d+(\.\d+)?\s?GB/i, human(img.size));
        if (upd && /update file/i.test(t)) t = t.replace(/\d+(\.\d+)?\s?MB/i, human(upd.size));
        if (t !== orig) n.nodeValue = t;
      });
    })
    .catch(function () { /* offline or rate-limited: keep the built-in links */ });
})();
