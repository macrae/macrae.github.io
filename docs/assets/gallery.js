/**
 * The gallery: faceted filtering, series collapse, lightbox, slideshow.
 *
 * The page works before this runs. Tiles are rendered server-side and every
 * facet pill is a real <a> to a fragment URL, so with JavaScript blocked you
 * still get the whole collection and a readable index of what is in it. This
 * upgrades those links into toggles and filters in place.
 *
 * FILTER SEMANTICS: OR inside a group, AND across groups. Picking `gold` and
 * `crystal` under Material shows both; adding `weathered` under Condition
 * narrows to images that are (gold OR crystal) AND weathered. ANDing
 * everywhere would make a second click inside one group always return nothing.
 *
 * SERIES: this archive was made by re-running prompts, so a "take" is not a
 * duplicate. Collapsed, one tile stands for each prompt and carries a link to
 * the whole run.
 *
 * Rewritten rather than patched again: four rounds of string edits left a
 * listener attached inside paint(), so every repaint added another one and a
 * single click toggled the mode twice -- back to where it started, silently.
 */
(function () {
  "use strict";

  var grid = document.getElementById("sm-grid");
  var dataEl = document.getElementById("sm-gallery-data");
  if (!grid || !dataEl) return;

  var items;
  try {
    items = JSON.parse(dataEl.textContent);
  } catch (e) {
    return;                       // leave the server-rendered page alone
  }

  var bySlug = {};
  var takes = {};
  items.forEach(function (it) {
    bySlug[it.s] = it;
    takes[it.r] = (takes[it.r] || 0) + 1;
  });

  var tiles = [].slice.call(grid.querySelectorAll(".sm-tile"));
  // THE TILE IS A WRAPPER and the link is its child, so the badge and the
  // arrows added below are the link's siblings rather than links and buttons
  // nested inside a link -- which HTML forbids and keyboards mishandle.
  function linkOf(tile) { return tile.querySelector(".sm-tile-link") || tile; }
  var pills = [].slice.call(document.querySelectorAll(".sm-pill"));
  var clearBtn = document.querySelector(".sm-clear");
  var activeBar = document.getElementById("sm-active");
  var playBtn = document.querySelector(".sm-play");
  var countEl = document.getElementById("sm-count");
  var box = document.getElementById("sm-lightbox");

  var curating = false;
  var selected = {};              // group -> [values]
  // ONE PER PROMPT IS THE GALLERY, not a mode. Every prompt here was run
  // several times and the takes differ by a seed; showing all of them made the
  // grid mostly repetition. The collapsed tile stands for the whole run and
  // flips through it on hover, so nothing is hidden -- there is just no longer
  // a switch for something nobody wanted switched off.
  // A SERIES PAGE SHOWS A RUN IN FULL and says so on the grid: collapsing
  // it there would leave one picture on a page that exists to show seven.
  var seriesMode = grid.dataset.allVersions !== "1";
  // NEWEST FIRST IS THE ORDER, and the SERVER renders it, so document order is
  // display order and a reader without JavaScript sees the same gallery. No
  // client-side sorting is left -- which also retires `docOrder`, the array
  // that once resurrected archived tiles because the archive handler pruned
  // `tiles` and not it.
  // ONE LONG SCROLL. The grid used to page in 120s behind a toggle, so the
  // answer to "show me everything" was a button you had to find BELOW 120
  // images. Every tile is lazily loaded, so what rendering them all costs is
  // the markup, not the pictures.
  var visible = [];
  var total = tiles.length;

  // ------------------------------------------------------------ filtering

  function matches(it) {
    for (var group in selected) {
      var want = selected[group];
      if (!want.length) continue;
      var has = (it.x && it.x[group]) || [];
      var ok = false;
      for (var i = 0; i < want.length; i++) {
        if (has.indexOf(want[i]) !== -1) { ok = true; break; }
      }
      if (!ok) return false;      // AND across groups
    }
    return true;
  }

  /** How many images a pill would yield, given every OTHER group's choice. */
  function availability(group, value) {
    var n = 0;
    for (var i = 0; i < items.length; i++) {
      var it = items[i], ok = true;
      for (var g in selected) {
        if (g === group || !selected[g].length) continue;
        var has = (it.x && it.x[g]) || [];
        var any = false;
        for (var j = 0; j < selected[g].length; j++) {
          if (has.indexOf(selected[g][j]) !== -1) { any = true; break; }
        }
        if (!any) { ok = false; break; }
      }
      if (ok && ((it.x && it.x[group]) || []).indexOf(value) !== -1) n++;
    }
    return n;
  }

  // ------------------------------------------------------------- painting

  function arrowsFor(tile) {
    var nav = tile.querySelector(".sm-takenav");
    if (nav) return nav;
    nav = document.createElement("span");
    nav.className = "sm-takenav";
    [["\u2039", -1], ["\u203A", 1]].forEach(function (pair) {
      var b = document.createElement("button");
      b.type = "button";
      b.textContent = pair[0];
      b.title = pair[1] < 0 ? "Previous version" : "Next version";
      b.setAttribute("aria-label", b.title);
      b.addEventListener("click", function (ev) {
        ev.preventDefault();
        ev.stopPropagation();
        step(tile, pair[1]);
      });
      nav.appendChild(b);
    });
    tile.appendChild(nav);
    return nav;
  }

  function badgeFor(tile) {
    var badge = tile.querySelector(".sm-takes");
    if (badge) return badge;
    badge = document.createElement("a");
    badge.className = "sm-takes";
    tile.appendChild(badge);
    return badge;
  }

  // ---------------------------------------------------- flipping a run
  //
  // A collapsed tile STANDS FOR a whole run and only ever showed one take of
  // it, so the other nineteen were invisible until you left the page. Hover
  // cycles them; the arrows step one at a time for a proper look.
  //
  // The siblings are found by filtering `tiles` at hover rather than from a
  // prebuilt map, deliberately: a map would be a third array holding tiles,
  // and archiving already resurrected a tile once by leaving it in the second
  // one. One pass over a thousand tiles on mouseenter costs nothing.
  var flipTimer = null;
  var flipped = null;
  var STILL = window.matchMedia
    && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function runOf(tile) {
    var it = bySlug[tile.dataset.slug];
    if (!it) return [];
    return tiles.filter(function (t) {
      var o = bySlug[t.dataset.slug];
      return o && o.r === it.r;
    });
  }

  var FADE_MS = 150;

  function fadeTo(img, src) {
    // A CROSSFADE WOULD NEED A SECOND LAYER; this dips and comes back.
    //
    // THE DIP HAS TO BE HELD. A first version swapped as soon as the new frame
    // loaded, which -- because every take is preloaded when the hover begins --
    // was the same tick: opacity went to 0.2 and back before the browser
    // painted either, so the rotation still cut. Measured by sampling computed
    // opacity every 60ms across a flip: it never left its resting value once.
    // The swap now waits for BOTH the image and the fade.
    if (img.getAttribute("src") === src) return;
    var pre = new Image();
    var ready = false, waited = false;
    function go() {
      if (!ready || !waited) return;
      img.src = src;
      img.style.opacity = "";
    }
    if (pre.complete) ready = true;
    else pre.onload = pre.onerror = function () { ready = true; go(); };
    pre.src = src;
    if (pre.complete) ready = true;
    img.style.opacity = "0.2";
    setTimeout(function () { waited = true; go(); }, FADE_MS);
  }

  function showTake(tile, run, n) {
    var take = run[((n % run.length) + run.length) % run.length];
    var it = bySlug[take.dataset.slug];
    if (!it) return;
    fadeTo(tile.querySelector("img"), "/gallery/images/" + it.t);
    // The link and the lightbox follow what is ON SCREEN. Clicking a tile
    // showing take 3 and landing on take 1 would be its own small betrayal.
    linkOf(tile).href = "/gallery/" + take.dataset.slug + "/";
    tile.dataset.take = take.dataset.slug;
    tile.dataset.takeIndex = String(((n % run.length) + run.length) % run.length);
    var badge = tile.querySelector(".sm-takes");
    if (badge) badge.textContent = (((n % run.length) + run.length) % run.length + 1)
      + " / " + run.length;
  }

  function restTake(tile) {
    var it = bySlug[tile.dataset.slug];
    if (!it) return;
    fadeTo(tile.querySelector("img"), "/gallery/images/" + it.t);
    linkOf(tile).href = "/gallery/" + tile.dataset.slug + "/";
    delete tile.dataset.take;
    delete tile.dataset.takeIndex;
    var badge = tile.querySelector(".sm-takes");
    var run = runOf(tile);
    if (badge) badge.textContent = run.length + " versions";
  }

  function stopFlip() {
    if (flipTimer) { clearInterval(flipTimer); flipTimer = null; }
    if (flipped) { restTake(flipped); flipped = null; }
  }

  function startFlip(tile) {
    if (!seriesMode) return;
    var run = runOf(tile);
    if (run.length < 2) return;
    stopFlip();
    flipped = tile;
    // Preload, or the first flip of each take is a blank frame.
    run.forEach(function (t) {
      var o = bySlug[t.dataset.slug];
      if (o) { var pre = new Image(); pre.src = "/gallery/images/" + o.t; }
    });
    if (STILL) return;            // arrows still work; nothing moves on its own
    var n = 0;
    flipTimer = setInterval(function () {
      n += 1;
      showTake(tile, run, n);
    }, 650);
  }

  function step(tile, by) {
    var run = runOf(tile);
    if (run.length < 2) return;
    if (flipTimer) { clearInterval(flipTimer); flipTimer = null; }
    flipped = tile;
    showTake(tile, run, (+tile.dataset.takeIndex || 0) + by);
  }

  function paint() {
    visible.forEach(function (tile) { tile.hidden = false; });

    if (countEl) {
      var head;
      if (seriesMode) {
        // Plain words. "216 prompts of 529 takes" was the archive's own
        // vocabulary, and a visitor has no reason to know it.
        head = visible.length + " pictures \u00b7 " + total + " with variations";
      } else {
        head = visible.length === total
          ? total + " images"
          : visible.length + " of " + total + " images";
      }
      countEl.textContent = head;
    }
  }

  function paintActive(active) {
    if (!activeBar) return;
    activeBar.textContent = "";
    activeBar.hidden = active === 0;
    if (!active) return;
    var label = document.createElement("span");
    label.className = "sm-active-label";
    // A ZERO RESULT NEEDS SAYING. Filters are OR within a group and AND across
    // groups, so two groups can easily agree on nothing -- leaving a blank
    // page under a panel full of options, which reads as a broken gallery
    // rather than an empty intersection.
    label.textContent = visible.length ? "Filtered by" : "Nothing matches";
    activeBar.appendChild(label);
    Object.keys(selected).sort().forEach(function (g) {
      (selected[g] || []).forEach(function (v) {
        var chip = document.createElement("button");
        chip.type = "button";
        chip.className = "sm-active-chip";
        chip.innerHTML = "";
        chip.appendChild(document.createTextNode(labelOf(g, v)));
        var x = document.createElement("span");
        x.textContent = "\u00d7";
        chip.appendChild(x);
        chip.title = "Remove this filter";
        chip.addEventListener("click", function () {
          selected[g] = (selected[g] || []).filter(function (o) { return o !== v; });
          if (!selected[g].length) delete selected[g];
          apply();
        });
        activeBar.appendChild(chip);
      });
    });
    var all = document.createElement("button");
    all.type = "button";
    all.className = "sm-active-clear";
    all.textContent = "Clear all";
    all.addEventListener("click", clearAll);
    activeBar.appendChild(all);
  }

  /** What a value is called on its pill: a theme's label, or the value. */
  function labelOf(group, value) {
    for (var i = 0; i < pills.length; i++) {
      if (pills[i].dataset.group === group && pills[i].dataset.value === value) {
        return pills[i].firstChild.textContent;
      }
    }
    return value.replace(/-/g, " ");
  }

  function clearAll() {
    selected = {};
    apply();
  }

  // No `keepShown` any more: there is nothing to keep. The grid renders every
  // matching tile, so filtering cannot lose your place in a pager.
  function apply() {
    var seen = {};
    visible = [];
    tiles.forEach(function (tile) {
      var it = bySlug[tile.dataset.slug];
      var show = !it || matches(it);
      if (show && seriesMode && it) {
        // The survivor of a run is its latest take in EITHER order: the
        // similarity ordering puts a prompt's takes together and sorts them
        // newest-first within the prompt, so the first one reached is the
        // latest either way.
        if (seen[it.r]) show = false;
        else seen[it.r] = true;
      }
      tile.hidden = true;
      if (show) visible.push(tile);
    });
    paint();

    // COUNTED FROM `selected`, not by walking the pills. A filter set on a
    // value that has no pill -- from the hero, or a theme folded into the
    // panel's <details> -- left the count at zero and the Clear button hidden,
    // with no way back to the whole gallery.
    var active = 0;
    for (var gk in selected) active += (selected[gk] || []).length;
    pills.forEach(function (pill) {
      var g = pill.dataset.group, v = pill.dataset.value;
      var on = (selected[g] || []).indexOf(v) !== -1;
      pill.classList.toggle("is-on", on);
      // Upgraded from a link to a toggle, so say so to assistive tech too.
      pill.setAttribute("role", "button");
      pill.setAttribute("aria-pressed", on ? "true" : "false");
      var n = availability(g, v);
      // Dim rather than remove: a facet that vanishes makes the collection
      // feel smaller than it is.
      pill.classList.toggle("is-off", n === 0 && !on);
      var badge = pill.querySelector("span");
      if (badge) badge.textContent = n;
    });
    if (clearBtn) clearBtn.hidden = active === 0;
    paintActive(active);

    tiles.forEach(function (tile) {
      var it = bySlug[tile.dataset.slug];
      var n = it ? takes[it.r] : 1;
      if (seriesMode && n > 1 && it) {
        var badge = badgeFor(tile);
        badge.href = "/gallery/series/" + it.rs + "/";
        badge.title = "See all " + n + " versions of this prompt";
        badge.textContent = n + " versions";
        badge.hidden = false;
        arrowsFor(tile).hidden = false;
        if (!tile.dataset.flipWired) {
          tile.dataset.flipWired = "1";
          tile.addEventListener("mouseenter", function () { startFlip(tile); });
          tile.addEventListener("mouseleave", stopFlip);
        }
      } else {
        var existing = tile.querySelector(".sm-takes");
        if (existing) existing.hidden = true;
        var nav = tile.querySelector(".sm-takenav");
        if (nav) nav.hidden = true;
        if (tile.dataset.take) restTake(tile);
      }
    });

    var parts = [];
    for (var g2 in selected) {
      if (selected[g2].length) parts.push(g2 + "=" + selected[g2].join(","));
    }
    history.replaceState(null, "", parts.length
      ? "#" + parts.join("&") : location.pathname);
  }

  // -------------------------------------------------------------- controls

  pills.forEach(function (pill) {
    pill.addEventListener("click", function (ev) {
      if (ev.metaKey || ev.ctrlKey || ev.shiftKey) return;
      ev.preventDefault();
      var g = pill.dataset.group, v = pill.dataset.value;
      var list = selected[g] || (selected[g] = []);
      var at = list.indexOf(v);
      if (at === -1) list.push(v); else list.splice(at, 1);
      apply();
    });
  });

  if (clearBtn) clearBtn.addEventListener("click", clearAll);


  if (playBtn) playBtn.hidden = false;

  (function fromHash() {
    var hash = decodeURIComponent(location.hash.slice(1));
    if (!hash) return;
    hash.split("&").forEach(function (part) {
      var bits = part.split("=");
      if (bits.length !== 2 || !bits[1]) return;
      selected[bits[0]] = bits[1].split(",");
    });
  })();
  apply();

  // ------------------------------------------------------------ the hero
  //
  // One image, chosen fresh on every visit, with its prompt and its facets
  // beside it: a caption underneath read as decoration, and there was nothing
  // saying the pick was random rather than curated. Clicking the image opens
  // the lightbox; any pill filters the grid and dismisses the hero.

  (function hero() {
    var box = document.getElementById("sm-hero");
    if (!box || !tiles.length) return;
    var tile = tiles[Math.floor(Math.random() * tiles.length)];
    var it = bySlug[tile.dataset.slug];
    if (!it) return;

    function dismiss() {
      box.hidden = true;
      box.textContent = "";
      window.scrollTo(0, 0);
    }

    var shut = document.createElement("button");
    shut.type = "button";
    shut.className = "sm-hero-close";
    shut.setAttribute("aria-label", "Close");
    shut.innerHTML = "&times;";
    shut.addEventListener("click", dismiss);
    box.appendChild(shut);

    var frame = document.createElement("a");
    frame.className = "sm-hero-frame";
    frame.href = "/gallery/" + tile.dataset.slug + "/";
    var img = document.createElement("img");
    // The full size when one exists, the thumbnail otherwise -- a staged image
    // has only a thumbnail and asking for the other file gives a 404.
    img.src = "/gallery/images/" + (it.hf ? it.f : it.t);
    img.alt = it.a || (it.p || "").slice(0, 120) || "Untitled";
    img.loading = "eager";
    frame.appendChild(img);
    frame.addEventListener("click", function (ev) {
      if (ev.metaKey || ev.ctrlKey || ev.shiftKey) return;   // let a new tab work
      ev.preventDefault();
      var at = visible.indexOf(tile);
      if (at === -1) {
        // THE PICK IS DRAWN FROM EVERY TAKE, and the grid shows one tile per
        // prompt -- so most picks are collapsed under a sibling and are not
        // in `visible` at all. The click then did nothing, silently, for
        // roughly three picks in five. Step the sibling to this take first,
        // the way the arrows do, and open that.
        var run = runOf(tile);
        for (var i = 0; i < run.length && at === -1; i++) {
          var k = visible.indexOf(run[i]);
          if (k !== -1) {
            if (flipTimer) { clearInterval(flipTimer); flipTimer = null; }
            flipped = run[i];
            showTake(run[i], run, run.indexOf(tile));
            at = k;
          }
        }
      }
      if (at !== -1) show(at);
    });
    box.appendChild(frame);

    var side = document.createElement("div");
    side.className = "sm-hero-side";

    var kicker = document.createElement("p");
    kicker.className = "sm-hero-kicker";
    kicker.textContent = "One of " + tiles.length + ", at random";
    // `tiles.length` is every take; the grid shows one per prompt.
    side.appendChild(kicker);

    if (it.p) {
      var prompt = document.createElement("p");
      prompt.className = "sm-hero-prompt";
      prompt.textContent = it.p;
      side.appendChild(prompt);
    }

    // EVERY FACET THIS IMAGE HAS, as live filters -- its theme and whatever
    // the lexicon matched. The panel already computed them per image, so this
    // is the same answer the pills give, not a second derivation.
    var pillbox = document.createElement("div");
    pillbox.className = "sm-hero-pills";
    var seen = {};
    function addPill(group, value, kind) {
      if (!value || seen[group + "\u0000" + value]) return;
      seen[group + "\u0000" + value] = 1;
      var b = document.createElement("button");
      b.type = "button";
      b.className = "sm-hero-pill" + (kind ? " is-" + kind : "");
      var text = (group === "theme" && tile.dataset.themeLabel)
        ? tile.dataset.themeLabel : labelOf(group, value);
      b.textContent = text;
      b.title = "Show everything in " + text;
      b.addEventListener("click", function () {
        selected = {};
        selected[group] = [value];
        apply();
        dismiss();
      });
      pillbox.appendChild(b);
    }
    if (tile.dataset.theme) addPill("theme", tile.dataset.theme, "theme");
    // `it.x` is {group: [values]} -- the same structure matches() reads, so
    // these pills filter on exactly what the panel filters on. It is NOT an
    // array of "group:value" strings, which is what this assumed at first and
    // would have rendered no pills at all.
    var fx = it.x || {};
    Object.keys(fx).sort().forEach(function (group) {
      (fx[group] || []).forEach(function (value) { addPill(group, value, ""); });
    });
    if (pillbox.children.length) side.appendChild(pillbox);

    var nav = document.createElement("div");
    nav.className = "sm-hero-nav";
    var all = document.createElement("button");
    all.type = "button";
    all.className = "sm-hero-all";
    all.textContent = "Browse all " + visible.length;
    all.addEventListener("click", dismiss);
    nav.appendChild(all);
    var again = document.createElement("button");
    again.type = "button";
    again.className = "sm-hero-again";
    again.textContent = "Show me another";
    again.addEventListener("click", function () {
      box.textContent = "";
      box.hidden = true;
      hero();
    });
    nav.appendChild(again);
    side.appendChild(nav);

    box.appendChild(side);
    box.hidden = false;
  })();

  // -------------------------------------------------------- local curation
  //
  // Probed once, and ABSENT rather than broken when missing. The deployed
  // site has no /curate, so these buttons never exist for a visitor.

  fetch("/curate/health").then(function (r) {
    return r.ok ? r.json() : null;
  }).catch(function () { return null; }).then(function (health) {
    if (!health || !health.ok) {
      // ABSENT RATHER THAN BROKEN is right for the deployed site, and WRONG
      // here. A preview build served without /curate looks identical to a
      // working curation page minus the X buttons, so an hour of clicking
      // archives nothing and there is nothing on screen to say why. It
      // happened. `data-page-all` marks a preview build; say so plainly.
      if (grid.dataset.pageAll === "1" && countEl) {
        var warn = document.createElement("p");
        warn.className = "sm-curate-off";
        warn.textContent = "Curation is off: this page was served without "
          + "/curate, so there are no archive buttons. Run `make curate` and "
          + "use the port it prints.";
        countEl.insertAdjacentElement("afterend", warn);
      }
      return;
    }
    document.body.classList.add("sm-curating");
    curating = true;

    // RECONCILE THE PAGE WITH THE FILE. This HTML was built at some point in
    // the past and archiving does not rebuild it, so without this a refresh
    // brings back every image already archived -- which reads as the work
    // having been thrown away when it is sitting safely in index.json.
    fetch("/curate/statuses").then(function (r) {
      return r.ok ? r.json() : null;
    }).then(function (statuses) {
      if (!statuses) return;
      var gone = 0;
      tiles.slice().forEach(function (tile) {
        if (statuses[tile.dataset.id] === "archived") {
          var at = tiles.indexOf(tile);
          if (at !== -1) tiles.splice(at, 1);
          tile.remove();
          gone++;
        }
      });
      if (gone) {
        total = tiles.length;
        apply();
      }
    }).catch(function () { /* stale page, nothing worse than before */ });
    tiles.forEach(function (tile) {
      var btn = document.createElement("button");
      btn.className = "sm-archive";
      btn.type = "button";
      btn.title = "Archive — hide from the site (kept in git)";
      btn.textContent = "×";
      btn.addEventListener("click", function (ev) {
        ev.preventDefault();
        ev.stopPropagation();
        btn.disabled = true;
        fetch("/curate/status", {
          method: "POST",
          headers: { "content-type": "application/json" },
          body: JSON.stringify({ ids: [tile.dataset.id], status: "archived" })
        }).then(function (r) { return r.json(); }).then(function (res) {
          if (!res.ok) { btn.disabled = false; return; }
          var at = tiles.indexOf(tile);
          if (at !== -1) tiles.splice(at, 1);
          total = tiles.length;
          tile.remove();
          apply();
        }).catch(function () { btn.disabled = false; });
      });
      tile.appendChild(btn);
    });
  }).catch(function () { /* no curation server */ });

  // -------------------------------------------------------------- lightbox

  if (!box) return;
  var img = box.querySelector("img");
  var cap = box.querySelector("figcaption");
  var at = -1;
  var timer = null;
  var fig = box.querySelector(".sm-lb-fig");
  var zoomed = false;
  var opener = null;              // where focus returns when the box closes
  var closeBtn = box.querySelector(".sm-lb-close");

  function show(i) {
    if (!visible.length) return;
    if (box.hidden) opener = document.activeElement;
    at = (i + visible.length) % visible.length;
    // `data-take` is set while a run is being flipped through: open the take
    // the reader is looking at, not the one the tile collapsed to.
    var it = bySlug[visible[at].dataset.take || visible[at].dataset.slug];
    if (!it) return;
    // Full size if one has been generated, thumbnail otherwise. A staged
    // image has only a thumbnail, and asking for the other file gave a 404
    // and an empty lightbox with the prompt sitting underneath it.
    // While curating, the local server hands over the ORIGINAL from the
    // archive, because judging a picture at 480px is guesswork. On the
    // deployed site that route does not exist and this falls through to the
    // published file.
    var thumb = "/gallery/images/" + it.t;
    img.onerror = function () {
      if (img.getAttribute("src") !== thumb) img.src = thumb;
    };
    img.src = curating
      ? "/curate/original/" + encodeURIComponent(visible[at].dataset.id)
      : "/gallery/images/" + (it.hf ? it.f : it.t);
    img.alt = it.a || it.p.slice(0, 120);
    cap.textContent = it.a ? it.a + " — " + it.p : it.p;
    setZoom(false);
    var wasHidden = box.hidden;
    box.hidden = false;
    document.body.style.overflow = "hidden";
    if (wasHidden) closeBtn.focus();
  }

  /**
   * Click to magnify, move to pan, click again to fit.
   *
   * The image is shown at its NATURAL size while zoomed -- these are AI
   * images and the thing worth inspecting is what the model actually drew at
   * the pixel level, so scaling past 1:1 would only show the upscaler's
   * opinion. Panning follows the cursor rather than needing a drag, because
   * inspecting means sweeping across a picture, not dragging it around.
   */
  function panTo(clientX, clientY) {
    if (!zoomed) return;
    var r = fig.getBoundingClientRect();
    var px = Math.min(1, Math.max(0, (clientX - r.left) / r.width));
    var py = Math.min(1, Math.max(0, (clientY - r.top) / r.height));
    var overX = Math.max(0, img.naturalWidth - r.width);
    var overY = Math.max(0, img.naturalHeight - r.height);
    img.style.transform = "translate(" + (-px * overX) + "px," +
                          (-py * overY) + "px)";
  }

  function setZoom(on, clientX, clientY) {
    // Nothing to magnify if the file on hand is already smaller than the
    // frame -- a staged image outside the curation server is a 480px
    // thumbnail, and blowing that up shows nothing but its own pixels.
    var r = fig.getBoundingClientRect();
    if (on && img.naturalWidth <= r.width + 8 && img.naturalHeight <= r.height + 8) {
      return;
    }
    zoomed = !!on;
    box.classList.toggle("is-zoomed", zoomed);
    if (zoomed) {
      panTo(clientX, clientY);
    } else {
      img.style.transform = "";
    }
  }

  function stop() {
    if (timer) { clearInterval(timer); timer = null; }
    if (playBtn) playBtn.textContent = "Slideshow";
  }

  function close() {
    box.hidden = true;
    document.body.style.overflow = "";
    stop();
    if (opener && opener.focus) opener.focus();
    opener = null;
  }

  tiles.forEach(function (tile) {
    linkOf(tile).addEventListener("click", function (ev) {
      if (ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.button !== 0) return;
      ev.preventDefault();
      show(visible.indexOf(tile));
    });
  });

  img.addEventListener("click", function (ev) {
    ev.stopPropagation();          // never close the lightbox by inspecting
    stop();                        // a slideshow that moves while you look is useless
    setZoom(!zoomed, ev.clientX, ev.clientY);
  });
  fig.addEventListener("mousemove", function (ev) { panTo(ev.clientX, ev.clientY); });
  fig.addEventListener("mouseleave", function () {
    if (zoomed) setZoom(false);
  });

  closeBtn.addEventListener("click", close);
  box.querySelector(".sm-lb-next").addEventListener("click", function () { stop(); show(at + 1); });
  box.querySelector(".sm-lb-prev").addEventListener("click", function () { stop(); show(at - 1); });
  box.addEventListener("click", function (ev) { if (ev.target === box) close(); });

  document.addEventListener("keydown", function (ev) {
    if (box.hidden) {
      // Escape means "back out" wherever you are: with no lightbox open, the
      // thing to back out of is the filter.
      if (ev.key === "Escape") clearAll();
      return;
    }
    if (ev.key === "Escape") {
      // Escape backs out one level: magnified, then the lightbox itself.
      if (zoomed) setZoom(false);
      else close();
    }
    else if (ev.key === "Tab") {
      // A modal keeps focus: Tab cycles its own three buttons.
      var stops = [].slice.call(box.querySelectorAll("button"));
      var i = stops.indexOf(document.activeElement);
      var next = ev.shiftKey ? (i <= 0 ? stops.length - 1 : i - 1)
                             : (i === -1 || i === stops.length - 1 ? 0 : i + 1);
      stops[next].focus();
      ev.preventDefault();
    }
    else if (ev.key === "ArrowRight") { stop(); show(at + 1); }
    else if (ev.key === "ArrowLeft") { stop(); show(at - 1); }
    else if (ev.key === "z" || ev.key === "Z") setZoom(!zoomed);
  });

  if (playBtn) {
    playBtn.addEventListener("click", function () {
      if (timer) { stop(); return; }
      if (box.hidden) show(0);
      playBtn.textContent = "Stop";
      timer = setInterval(function () { show(at + 1); }, 3500);
    });
  }
})();
