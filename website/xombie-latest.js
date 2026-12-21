/* Xombie OS website loader. The page loads this file; this file loads the real script
 * (xombie-site.js) with a stamp that changes every hour, so browsers that have this loader
 * saved still pick up changes to the site within the hour, without a hard refresh. */
(function () {
  var s = document.createElement("script");
  s.src = "https://cdn.jsdelivr.net/gh/Xombi3/xombie-os@main/website/xombie-site.js?h=" + Math.floor(Date.now() / 3600000);
  s.async = false;
  document.head.appendChild(s);
})();
