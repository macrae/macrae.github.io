/* The picture viewer: a gallery's pictures one at a time, over the page.
 *
 * OPT-IN, with `viewer: true` in a piece's or a chapter's front matter. The
 * page then carries a <template id="sm-viewer"> (its words come from
 * content/site.toml) and this script. It takes over every link inside a
 * `.sm-gallery` that points at a picture; WITHOUT THIS SCRIPT THOSE LINKS
 * STILL OPEN THE PICTURE, which is the fallback.
 *
 * Close: the X, Escape, a tap outside the picture, or Back.
 * Move:  the arrows on screen, the arrow keys, or a swipe. It wraps.
 */
(function () {
  "use strict";
  var template = document.getElementById("sm-viewer");
  var links = Array.prototype.filter.call(
    document.querySelectorAll(".sm-gallery a[href]"),
    function (a) { return /\.(webp|png|jpe?g|gif|avif)$/i.test(a.pathname); });
  if (!template || !links.length || typeof HTMLDialogElement !== "function") return;

  document.body.appendChild(template.content.cloneNode(true));
  var dialog = document.querySelector("dialog.sm-viewer");
  var picture = dialog.querySelector(".sm-viewer-img");
  var caption = dialog.querySelector(".sm-viewer-name");
  var count = dialog.querySelector(".sm-viewer-count");
  var more = dialog.querySelector(".sm-viewer-more");
  var at = 0, opener = null;

  function show(i) {
    at = (i + links.length) % links.length;          // wraps both ways
    var link = links[at], thumb = link.querySelector("img");
    picture.src = link.href;
    picture.alt = thumb ? thumb.alt : "";
    caption.textContent = picture.alt;
    count.textContent = (at + 1) + " / " + links.length;
    // The picture's own caption link (where it leads, in its own words).
    var figure = link.closest("figure");
    var about = figure && figure.querySelector("figcaption a[href]");
    more.hidden = !about;
    if (about) { more.href = about.href; more.textContent = about.textContent; }
    // The neighbours, so the next step is already there.
    [at + 1, at - 1].forEach(function (n) {
      new Image().src = links[(n + links.length) % links.length].href;
    });
  }

  function open(i, from) {
    opener = from;
    show(i);
    dialog.showModal();
    document.documentElement.classList.add("sm-viewer-open");
    // Back closes the viewer instead of leaving the page.
    history.pushState({ smViewer: true }, "");
  }

  function close() {
    if (dialog.open) dialog.close();
  }

  dialog.addEventListener("close", function () {
    document.documentElement.classList.remove("sm-viewer-open");
    picture.removeAttribute("src");
    if (history.state && history.state.smViewer) history.back();
    if (opener) {
      // Where you stopped, not where you started.
      var here = links[at];
      here.focus({ preventScroll: true });
      here.scrollIntoView({ block: "nearest" });
      opener = null;
    }
  });
  window.addEventListener("popstate", close);

  links.forEach(function (link, i) {
    link.addEventListener("click", function (event) {
      // A new tab, a new window, a download: the visitor asked for the file.
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button) return;
      event.preventDefault();
      open(i, link);
    });
  });

  dialog.querySelector(".sm-viewer-close").addEventListener("click", close);
  dialog.querySelector(".sm-viewer-prev").addEventListener("click", function () { show(at - 1); });
  dialog.querySelector(".sm-viewer-next").addEventListener("click", function () { show(at + 1); });
  // Outside the picture and its controls is the backdrop.
  dialog.addEventListener("click", function (event) {
    if (event.target === dialog || event.target.classList.contains("sm-viewer-stage")) close();
  });
  dialog.addEventListener("keydown", function (event) {
    if (event.key === "ArrowLeft") { show(at - 1); event.preventDefault(); }
    if (event.key === "ArrowRight") { show(at + 1); event.preventDefault(); }
  });

  // A swipe: mostly sideways, and far enough to be meant.
  var startX = null, startY = null;
  dialog.addEventListener("touchstart", function (event) {
    if (event.touches.length !== 1) { startX = null; return; }
    startX = event.touches[0].clientX; startY = event.touches[0].clientY;
  }, { passive: true });
  dialog.addEventListener("touchend", function (event) {
    if (startX === null) return;
    var dx = event.changedTouches[0].clientX - startX;
    var dy = event.changedTouches[0].clientY - startY;
    startX = null;
    if (Math.abs(dx) > 45 && Math.abs(dx) > 1.5 * Math.abs(dy)) show(at + (dx < 0 ? 1 : -1));
  }, { passive: true });
})();
