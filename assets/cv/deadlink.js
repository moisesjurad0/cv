(function () {
  // Only paths under <baseurl>/d/ are documented-CV links; every other 404 keeps the plain page.
  function isDocPath(pathname) {
    return /^\/cv\/d(\/|$)/.test(pathname);
  }

  function show() {
    var box = document.getElementById("dead-link");
    if (!box) return;
    var plain = document.getElementById("plain-404");
    if (plain) plain.hidden = true;
    box.hidden = false;
    var seconds = parseInt(box.getAttribute("data-seconds") || "8", 10);
    var target = box.getAttribute("data-redirect");
    var fill = box.querySelector(".dead-bar-fill");
    var count = box.querySelector(".dead-count");
    if (fill) {
      fill.style.transition = "width " + seconds + "s linear";
      requestAnimationFrame(function () { requestAnimationFrame(function () { fill.style.width = "100%"; }); });
    }
    var left = seconds;
    var timer = setInterval(function () {
      left -= 1;
      if (count) count.textContent = String(Math.max(left, 0));
      if (left <= 0) { clearInterval(timer); location.replace(target); }
    }, 1000);
  }

  var api = { isDocPath: isDocPath, show: show };
  if (typeof module !== "undefined" && module.exports) {
    module.exports = api;
  } else {
    window.cvDeadLink = api;
    if (document.getElementById("plain-404") && isDocPath(location.pathname)) show();
  }
})();
