/* Card previews: hover a card's name, see the card, as on Mana Map.
 *
 * OPT-IN, with `card_previews: true` in a piece's or a chapter's front
 * matter. It finds every link carrying `data-card` (the card's picture,
 * shipped beside the page) and shows that picture beside the pointer, with
 * the link's own text as the name and `data-type` as the type line. The
 * words are the page's; this script holds none. WITHOUT IT THE LINK STILL
 * OPENS THE CARD ON THE MAP, which is the fallback.
 *
 * Hover or keyboard focus shows it; leaving, blur, Escape or a scroll hides
 * it. A touch goes straight through to the link: there is no hover to show.
 */
(function () {
  "use strict";
  var links = document.querySelectorAll("a[data-card]");
  if (!links.length) return;

  var tip = document.createElement("div");
  tip.className = "sm-cardtip";
  tip.setAttribute("aria-hidden", "true");
  var name = document.createElement("div");
  name.className = "sm-cardtip-name";
  var type = document.createElement("div");
  type.className = "sm-cardtip-type";
  var img = document.createElement("img");
  img.alt = "";
  img.decoding = "async";
  tip.appendChild(name);
  tip.appendChild(type);
  tip.appendChild(img);
  document.body.appendChild(tip);

  var current = null, touch = false;

  function place(x, y) {
    var w = tip.offsetWidth, h = tip.offsetHeight;
    var W = document.documentElement.clientWidth, H = window.innerHeight;
    var left = x + 22 + w <= W - 8 ? x + 22 : Math.max(8, x - 22 - w);
    var top = Math.max(8, Math.min(y - h / 3, H - h - 8));
    tip.style.left = left + "px";
    tip.style.top = top + "px";
  }

  function show(link, x, y) {
    if (current !== link) {
      current = link;
      name.textContent = link.textContent;
      type.textContent = link.getAttribute("data-type") || "";
      img.classList.remove("sm-in");
      img.onload = function () { if (current === link) img.classList.add("sm-in"); };
      img.src = link.getAttribute("data-card");
    }
    tip.classList.add("sm-on");
    place(x, y);
  }

  function hide() {
    current = null;
    tip.classList.remove("sm-on");
  }

  Array.prototype.forEach.call(links, function (link) {
    link.addEventListener("pointerdown", function (e) { touch = e.pointerType !== "mouse"; });
    link.addEventListener("pointerenter", function (e) {
      if (e.pointerType === "mouse") show(link, e.clientX, e.clientY);
    });
    link.addEventListener("pointermove", function (e) {
      if (e.pointerType === "mouse" && current === link) place(e.clientX, e.clientY);
    });
    link.addEventListener("pointerleave", hide);
    link.addEventListener("focus", function () {
      if (touch) return;
      var r = link.getBoundingClientRect();
      show(link, r.right, r.top + r.height / 2);
    });
    link.addEventListener("blur", hide);
  });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape") hide(); });
  window.addEventListener("scroll", hide, { passive: true });
})();
