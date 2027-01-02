/* Xombie OS website loader. The page loads this file; this file loads the real script
 * (xombie-site.js) from GitHub Pages, which always serves the newest copy within minutes.
 * (jsDelivr's "@main" can hand out yesterday's file for hours, so it is only the spare.)
 * After changing anything in website/, run: sh website/publish.sh <folder with the gh-pages branch> */
(function () {
  function load(src, spare) {
    var s = document.createElement("script");
    s.src = src;
    s.async = false;
    if (spare) s.onerror = function () { load(spare); };
    document.head.appendChild(s);
  }
  load("https://xombi3.github.io/xombie-os/site/xombie-site.js?t=" + Math.floor(Date.now() / 600000),
       "https://cdn.jsdelivr.net/gh/Xombi3/xombie-os@main/website/xombie-site.js");
})();
