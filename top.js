// The light/dark switch in the bar of docs.amate.ai's own pages and req-tools' pages.
// Loaded in <head> without defer, so a scheme chosen earlier applies before the page paints.
// With nothing chosen, the page follows the device (prefers-color-scheme in /top.css).
(function () {
  var KEY = "docs-amate-ai-scheme";
  var root = document.documentElement;
  try {
    var saved = localStorage.getItem(KEY);
    if (saved === "light" || saved === "dark") root.dataset.scheme = saved;
  } catch (e) { /* storage blocked: follow the device */ }
  document.addEventListener("click", function (ev) {
    var button = ev.target.closest && ev.target.closest(".scheme-toggle");
    if (button) {
      var dark = root.dataset.scheme ? root.dataset.scheme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
      root.dataset.scheme = dark ? "light" : "dark";
      try { localStorage.setItem(KEY, root.dataset.scheme); } catch (e) { /* not kept */ }
      return;
    }
    // A click outside an open language menu closes it.
    document.querySelectorAll(".bar-menu[open]").forEach(function (menu) {
      if (!menu.contains(ev.target)) menu.removeAttribute("open");
    });
  });
})();
