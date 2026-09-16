// Runs in the head before paint. External so the existing strict CSP permits it.
// Keep the timeout independent of script.js: content must survive a failed load.
(function (d) {
  d.classList.add("js-reveal");
  setTimeout(function () {
    if (!window.__revealReady) d.classList.remove("js-reveal");
  }, 2000);
})(document.documentElement);
