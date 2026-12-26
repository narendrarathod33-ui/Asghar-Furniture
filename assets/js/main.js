/* Asghar Furniture — lightweight storefront behavior (no dependencies) */
(function () {
  "use strict";

  /* ---------- Footer year ---------- */
  var yearEl = document.getElementById("year");
  if (yearEl) yearEl.textContent = new Date().getFullYear();

  /* ---------- Mobile menu: category drill-down panels ---------- */
  var menuBtn = document.getElementById("menuBtn");
  var mainNav = document.getElementById("mainNav");
  var header = document.getElementById("siteHeader");
  if (menuBtn && mainNav) {
    var mobileNav = window.matchMedia("(max-width: 960px)");
    var menuOpen = false;
    var activeGroup = null;
    var rootScroll = 0;
    var menuHeightFrame = 0;
    var overlay = document.createElement("div");
    overlay.className = "nav-overlay";
    overlay.setAttribute("aria-hidden", "true");
    document.body.appendChild(overlay);

    var groups = [];
    mainNav.querySelectorAll(".nav-item").forEach(function (item, index) {
      var link = item.querySelector("a");
      var sub = item.querySelector(".nav-sub");
      if (!link || !sub) return;
      if (!sub.id) sub.id = "navSub-" + index;
      var name = link.textContent.trim();
      item.classList.add("has-sub");
      link.setAttribute("aria-controls", sub.id);
      if (mobileNav.matches) link.setAttribute("aria-expanded", "false");

      var panelHead = document.createElement("span");
      panelHead.className = "nav-panel-head";
      var back = document.createElement("button");
      back.type = "button";
      back.className = "nav-panel-back";
      back.textContent = "← Categories";
      back.setAttribute("aria-label", "Back to categories");
      var title = document.createElement("span");
      title.className = "nav-panel-title";
      title.textContent = name;
      var hint = document.createElement("span");
      hint.className = "nav-panel-hint";
      hint.textContent = "Swipe right to go back";
      panelHead.appendChild(back);
      panelHead.appendChild(title);
      panelHead.appendChild(hint);
      sub.insertBefore(panelHead, sub.firstChild);

      var shopAll = document.createElement("a");
      shopAll.className = "nav-shop-all";
      shopAll.href = link.getAttribute("href");
      shopAll.textContent = "Shop all " + name;
      sub.insertBefore(shopAll, panelHead.nextSibling);

      var group = { item: item, link: link, sub: sub, back: back };
      groups.push(group);
      link.addEventListener("click", function (e) {
        if (!mobileNav.matches || e.button > 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
        e.preventDefault();
        e.stopPropagation();
        openSubmenu(group);
      });
      back.addEventListener("click", function (e) { e.stopPropagation(); closeSubmenu(true); });
    });

    function setSubmenu(group, open) {
      group.item.classList.toggle("sub-open", open);
      if (mobileNav.matches) group.link.setAttribute("aria-expanded", open ? "true" : "false");
    }

    function openSubmenu(group) {
      if (activeGroup === group) return;
      if (!activeGroup) rootScroll = mainNav.scrollTop;
      else setSubmenu(activeGroup, false);
      activeGroup = group;
      setSubmenu(group, true);
      mainNav.classList.add("has-panel");
      mainNav.scrollTop = 0;
      group.back.focus();
    }

    function closeSubmenu(restoreFocus) {
      if (!activeGroup) return;
      var group = activeGroup;
      setSubmenu(group, false);
      activeGroup = null;
      mainNav.classList.remove("has-panel");
      mainNav.scrollTop = rootScroll;
      if (restoreFocus) group.link.focus();
    }

    function syncMenuHeight() {
      if (!menuOpen || !header) return;
      var viewportBottom = window.innerHeight;
      if (window.visualViewport) viewportBottom = Math.min(viewportBottom, window.visualViewport.height + window.visualViewport.offsetTop);
      var available = Math.max(0, Math.floor(viewportBottom - header.getBoundingClientRect().bottom));
      mainNav.style.setProperty("--nav-max-height", available + "px");
    }

    function queueMenuHeight() {
      if (!menuOpen || menuHeightFrame) return;
      menuHeightFrame = window.requestAnimationFrame(function () {
        menuHeightFrame = 0;
        syncMenuHeight();
      });
    }

    function setMenu(open, restoreFocus) {
      if (open === menuOpen) return;
      menuOpen = open;
      mainNav.classList.toggle("open", open);
      if (header) header.classList.toggle("nav-open", open);
      document.body.classList.toggle("nav-open", open);
      menuBtn.setAttribute("aria-expanded", open ? "true" : "false");
      menuBtn.setAttribute("aria-label", open ? "Close menu" : "Open menu");
      if (open) syncMenuHeight();
      else {
        closeSubmenu(false);
        mainNav.scrollTop = 0;
      }
      if (restoreFocus) menuBtn.focus();
    }

    menuBtn.addEventListener("click", function () { setMenu(!menuOpen); });
    mainNav.addEventListener("click", function (e) {
      if (e.target.closest("a")) setMenu(false);
    });
    document.addEventListener("click", function (e) {
      if (menuOpen && !mainNav.contains(e.target) && !menuBtn.contains(e.target)) setMenu(false);
    });
    document.addEventListener("keydown", function (e) {
      if (!menuOpen || e.key !== "Escape") return;
      e.preventDefault();
      if (activeGroup) closeSubmenu(true);
      else setMenu(false, true);
    });
    document.addEventListener("focusin", function (e) {
      if (menuOpen && header && !header.contains(e.target)) setMenu(false);
    });
    window.addEventListener("resize", queueMenuHeight, { passive: true });
    window.addEventListener("scroll", queueMenuHeight, { passive: true });
    if (window.visualViewport) {
      window.visualViewport.addEventListener("resize", queueMenuHeight, { passive: true });
      window.visualViewport.addEventListener("scroll", queueMenuHeight, { passive: true });
    }
    function onMenuBreakpoint() {
      setMenu(false);
      closeSubmenu(false);
      groups.forEach(function (group) {
        if (mobileNav.matches) group.link.setAttribute("aria-expanded", "false");
        else group.link.removeAttribute("aria-expanded");
      });
    }
    if (mobileNav.addEventListener) mobileNav.addEventListener("change", onMenuBreakpoint);
    else if (mobileNav.addListener) mobileNav.addListener(onMenuBreakpoint);

    /* Swipe right: back within the menu, or back a page from the left edge. */
    var swipe = null;
    var suppressClickUntil = 0;
    var backFab = document.querySelector(".back-fab[data-back]");
    if (backFab) backFab.title = "Swipe right from the left edge to go back";
    function swipeTargetIgnored(target) {
      return target && target.closest && target.closest(".rail, .pd-gallery, .home-slider, input, textarea, select, [data-no-swipe]");
    }
    function modalOpen() {
      return document.querySelector(".m-search:not([hidden]), .mini-drawer.open, .cust-overlay:not([hidden]), .pd-lightbox:not([hidden])");
    }
    document.addEventListener("touchstart", function (e) {
      swipe = null;
      if (e.touches.length !== 1 || modalOpen()) return;
      var touch = e.touches[0];
      var inMenu = menuOpen && (mainNav.contains(e.target) || menuBtn.contains(e.target) || e.target === overlay);
      var edge = touch.clientX <= Math.min(96, window.innerWidth * .25);
      if (!inMenu && (menuOpen || !edge || (swipeTargetIgnored(e.target) && touch.clientX > 24))) return;
      swipe = { x: touch.clientX, y: touch.clientY, time: Date.now(), inMenu: inMenu };
    }, { passive: true });
    document.addEventListener("touchmove", function (e) {
      if (swipe && e.touches.length !== 1) swipe = null;
    }, { passive: true });
    document.addEventListener("touchend", function (e) {
      if (!swipe || !e.changedTouches.length) return;
      var start = swipe;
      swipe = null;
      var touch = e.changedTouches[0];
      var dx = touch.clientX - start.x;
      var dy = touch.clientY - start.y;
      if (dx < 75 || Math.abs(dy) > 60 || Math.abs(dx) < Math.abs(dy) * 1.5 || Date.now() - start.time > 1000) return;
      suppressClickUntil = Date.now() + 300;
      if (start.inMenu && menuOpen) {
        if (activeGroup) closeSubmenu(true);
        else setMenu(false, true);
      } else if (!menuOpen) {
        if (backFab) backFab.click();
        else if (window.history.length > 1) window.history.back();
        else window.location.href = (document.body && document.body.getAttribute("data-root-prefix")) || "./";
      }
    }, { passive: true });
    document.addEventListener("touchcancel", function () { swipe = null; }, { passive: true });
    document.addEventListener("click", function (e) {
      if (e.isTrusted && Date.now() < suppressClickUntil) {
        e.preventDefault();
        e.stopImmediatePropagation();
      }
    }, true);
  }

  /* ---------- Sticky header shadow + back-to-top button ---------- */
  var toTop = document.getElementById("toTop");
  var ticking = false;

  function onScroll() {
    var y = window.scrollY || document.documentElement.scrollTop;
    if (header) header.classList.toggle("scrolled", y > 8);
    if (toTop) toTop.classList.toggle("show", y > 600);
    ticking = false;
  }
  window.addEventListener("scroll", function () {
    if (!ticking) {
      window.requestAnimationFrame(onScroll);
      ticking = true;
    }
  }, { passive: true });
  onScroll();

  if (toTop) {
    toTop.addEventListener("click", function () {
      window.scrollTo({ top: 0, behavior: "smooth" });
    });
  }

  /* ---------- Product rail arrow buttons ---------- */
  document.querySelectorAll(".rail-wrap").forEach(function (wrap) {
    var rail = wrap.querySelector(".rail");
    if (!rail) return;
    var amount = rail.clientWidth * 0.8;
    var prev = wrap.querySelector(".rail-btn.prev");
    var next = wrap.querySelector(".rail-btn.next");
    if (prev) prev.addEventListener("click", function () {
      rail.scrollBy({ left: -amount, behavior: "smooth" });
    });
    if (next) next.addEventListener("click", function () {
      rail.scrollBy({ left: amount, behavior: "smooth" });
    });
  });

  /* ---------- Testimonial marquee: duplicate track for seamless loop ---------- */
  var track = document.querySelector(".marquee-track");
  if (track) {
    Array.prototype.slice.call(track.children).forEach(function (review) {
      var clone = review.cloneNode(true);
      clone.setAttribute("aria-hidden", "true");
      track.appendChild(clone);
    });
  }
})();

/* --- Listing filters: subcategory chips + sort + catalog search --- */
(function () {
  "use strict";
  document.querySelectorAll(".product-grid").forEach(function (grid) {
    var container = grid.parentElement;
    if (!container) return;
    var chips = container.querySelectorAll(".sub-chip");
    var sortSel = container.querySelector("#sortSelect");
    var searchInput = container.querySelector("#catalogSearch");
    if (!chips.length && !sortSel && !searchInput) return;
    var cards = Array.prototype.slice.call(grid.querySelectorAll(".card"));
    if (!cards.length) return;
    cards.forEach(function (c, i) { c.dataset.idx = i; });
    var countEl = container.querySelector(".count-label");
    var navType = "";
    try { var _nt = performance.getEntriesByType && performance.getEntriesByType("navigation")[0]; navType = _nt ? _nt.type : ""; } catch (e) {}
    var lsKey = "af_listing_" + window.location.pathname;
    var savedState = {};
    if (navType === "back_forward" || navType === "reload") {
      try { savedState = JSON.parse(sessionStorage.getItem(lsKey)) || {}; } catch (e) {}
    }
    var state = { sub: savedState.sub || "all", sort: savedState.sort || "popular", q: savedState.q || "" };
    var hero = document.querySelector(".cat-hero[data-hero-fit]");
    var heroImage = hero && hero.querySelector("img");
    var defaultHero = heroImage ? { src: heroImage.getAttribute("src"), alt: heroImage.getAttribute("alt"), fit: hero.getAttribute("data-hero-fit") } : null;
    function updateHero() {
      if (!hero || !heroImage || !defaultHero) return;
      var selected = null;
      chips.forEach(function (chip) { if (chip.getAttribute("data-sub") === state.sub) selected = chip; });
      var src = selected && selected.getAttribute("data-hero-image");
      var fit = selected && selected.getAttribute("data-hero-fit");
      var alt = selected && selected.textContent.trim();
      if (!src && selected && state.sub !== "all") {
        var matching = cards.filter(function (card) { return card.getAttribute("data-sub") === state.sub; })[0];
        var image = matching && matching.querySelector("img");
        if (image) { src = image.getAttribute("src"); fit = "contain"; }
      }
      src = src || defaultHero.src;
      fit = fit || defaultHero.fit;
      alt = alt && state.sub !== "all" ? alt : defaultHero.alt;
      if (heroImage.getAttribute("src") !== src) heroImage.setAttribute("src", src);
      heroImage.alt = alt;
      hero.setAttribute("data-hero-fit", fit);
      hero.style.setProperty("--cat-hero-image", "url(" + JSON.stringify(src) + ")");
    }
    function priceOf(c) {
      var v = parseFloat(c.getAttribute("data-price"));
      return isNaN(v) ? 0 : v;
    }
    function apply() {
      try { sessionStorage.setItem(lsKey, JSON.stringify(state)); } catch (e) {}
      var visible = cards.filter(function (c) {
        var okSub = state.sub === "all" || c.getAttribute("data-sub") === state.sub;
        var name = (c.getAttribute("data-name") || "").toLowerCase();
        var okQ = !state.q || name.indexOf(state.q) !== -1;
        return okSub && okQ;
      });
      var ordered = cards.slice();
      if (state.sort === "price-asc") {
        ordered.sort(function (a, b) { return priceOf(a) - priceOf(b); });
      } else if (state.sort === "price-desc") {
        ordered.sort(function (a, b) { return priceOf(b) - priceOf(a); });
      } else {
        ordered.sort(function (a, b) { return a.dataset.idx - b.dataset.idx; });
      }
      ordered.forEach(function (c) { grid.appendChild(c); });
      cards.forEach(function (c) { c.style.display = "none"; });
      visible.forEach(function (c) { c.style.display = ""; });
      chips.forEach(function (chip) {
        var active = chip.getAttribute("data-sub") === state.sub;
        chip.classList.toggle("active", active);
        chip.setAttribute("aria-pressed", active ? "true" : "false");
      });
      updateHero();
      if (countEl) {
        countEl.textContent = (visible.length === cards.length)
          ? cards.length + " products"
          : "Showing " + visible.length + " of " + cards.length + " products";
      }
    }
    chips.forEach(function (chip) {
      chip.addEventListener("click", function () {
        state.sub = chip.getAttribute("data-sub");
        apply();
      });
    });
    if (sortSel) {
      sortSel.addEventListener("change", function () {
        state.sort = sortSel.value;
        apply();
      });
    }
    if (searchInput) {
      var params = new URLSearchParams(window.location.search);
      if (params.get("q")) {
        searchInput.value = params.get("q");
        state.q = params.get("q").trim().toLowerCase();
      } else if (state.q) {
        searchInput.value = state.q;
      }
      searchInput.addEventListener("input", function () {
        state.q = searchInput.value.trim().toLowerCase();
        apply();
      });
      if (state.q) apply();
    }
    chips.forEach(function (chip) {
      var active = chip.getAttribute("data-sub") === state.sub;
      chip.classList.toggle("active", active);
      chip.setAttribute("aria-pressed", active ? "true" : "false");
    });
    if (sortSel && state.sort) sortSel.value = state.sort;
    if (savedState.sub || savedState.sort || savedState.q) apply();
    else updateHero();
  });

  /* Enquiry/contact forms: validate locally; only the same-origin backend can send. */
  document.querySelectorAll(".enquiry-form").forEach(function (form) {
    var pending = false, button = form.querySelector('[type="submit"]');
    var status = form.parentElement && form.parentElement.querySelector(".form-success");
    function message(text, ok) {
      if (!status) return;
      status.textContent = text; status.hidden = false; status.classList.add("show"); status.classList.toggle("error", !ok);
    }
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      if (pending) return;
      var data = {}, invalid = null;
      form.querySelectorAll("input:not([type=hidden]), textarea, select").forEach(function (field) {
        var value = (field.value || "").trim(), name = field.name;
        if (name) data[name] = value;
        field.removeAttribute("aria-invalid");
        if (field.required && !value) invalid = invalid || field;
        if (value && field.type === "email" && !afValidEmail(value)) invalid = invalid || field;
        if (value && field.type === "tel" && !afValidPhone(value)) invalid = invalid || field;
      });
      if (invalid) {
        invalid.setAttribute("aria-invalid", "true"); invalid.focus();
        message(invalid.type === "email" ? "Please enter a valid email address." : invalid.type === "tel" ? "Please enter a valid phone number." : "Please complete the required fields.", false);
        return;
      }
      var trap = form.querySelector('[name="website"]');
      if (trap && trap.value) { message("Could not send your enquiry. Please try again.", false); return; }
      pending = true;
      if (button) { button.disabled = true; button.setAttribute("aria-busy", "true"); }
      afRequest("forms/enquiry", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) })
        .then(afJsonResponse).then(function (res) {
          if (res.ok && res.data.ok !== false) { message(res.data.message || "Thank you! Your enquiry has been sent.", true); form.reset(); }
          else message(res.data.message || "Could not send your enquiry. Please try again or use the contact details on this site.", false);
        }).catch(function () { message("Network error. Your enquiry was not sent. Please try again.", false); })
        .finally(function () { pending = false; if (button) { button.disabled = false; button.removeAttribute("aria-busy"); } });
    });
  });
})();

/* ---------- Product pages: gallery, tabs, cart, sticky bar, recently viewed ---------- */
(function () {
  function escHtml(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function fmtMoney(n) {
    return Number(n || 0).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }
  function closestEl(el, sel) { return el && el.closest ? el.closest(sel) : null; }

  /* ----- Cart (official af_cart_v1 store) ----- */
  var CART_KEY = "af_cart_v1";
  function rootPrefix() {
    var p = document.body && document.body.getAttribute("data-root-prefix");
    return p || "../";
  }
  function dirhamIcon(size) {
    size = size || 18;
    return '<img class="aed-icon" src="' + rootPrefix() + 'assets/img/icons/uae-dirham.png" alt="AED" width="' + size + '" height="' + size + '">';
  }
  function priceHtml(amount, currency) {
    if (currency && currency !== "AED") return escHtml(currency) + " " + fmtMoney(amount);
    return '<span class="price-wrap">' + dirhamIcon() + fmtMoney(amount) + "</span>";
  }
  function cartKeyFor(item) {
    var attrs = item.attrs && Object.keys(item.attrs).length ? JSON.stringify(item.attrs) : "";
    return (item.productId || item.slug || "") + "::" + (item.variantId || "") + "::" + attrs;
  }
  function normalizeItem(it) {
    if (!it || typeof it !== "object" || Array.isArray(it)) return null;
    var title = typeof (it.title || it.name) === "string" ? (it.title || it.name).trim() : "";
    var slug = typeof (it.slug || it.productId) === "string" ? afSafeLocalPath(it.slug || it.productId) : "";
    if (!title || !slug) return null;
    var attrs = {};
    if (it.attrs && typeof it.attrs === "object" && !Array.isArray(it.attrs)) {
      Object.keys(it.attrs).slice(0, 12).forEach(function (key) {
        var value = it.attrs[key];
        if (typeof value === "string" || typeof value === "number") attrs[String(key).slice(0, 50)] = String(value).slice(0, 150);
      });
    }
    var qty = Math.floor(Number(it.qty) || 1), price = Number(it.price);
    if (!isFinite(price) || price < 0) price = 0;
    price = Math.min(price, 10000000);
    var compare = Number(it.compareAtPrice);
    var out = {
      productId: String(it.productId || slug).slice(0, 150), slug: slug.slice(0, 150), title: title.slice(0, 200),
      sku: typeof it.sku === "string" ? it.sku.slice(0, 100) : "", price: price,
      compareAtPrice: isFinite(compare) && compare > price && compare <= 10000000 ? compare : null,
      qty: Math.max(1, Math.min(10, qty)), image: afSafeLocalPath(it.image), currency: "AED",
      variantId: typeof it.variantId === "string" ? it.variantId.slice(0, 200) : null,
      href: afSafeLocalPath(it.href), attrs: attrs, option: typeof it.option === "string" ? it.option.slice(0, 150) : ""
    };
    out.key = cartKeyFor(out);
    return out;
  }
  function loadCartItems() {
    var raw = null;
    try { raw = JSON.parse(localStorage.getItem(CART_KEY)); } catch (e) {}
    var arr = [];
    if (Array.isArray(raw)) arr = raw;
    else if (raw && Array.isArray(raw.items)) arr = raw.items;
    var out = [];
    arr.forEach(function (it) { var n = normalizeItem(it); if (n) out.push(n); });
    return out;
  }
  function saveCartItems(items) {
    try { localStorage.setItem(CART_KEY, JSON.stringify({ items: items })); } catch (e) {}
    updateBadge();
  }
  function cartSubtotal(items) { return (items || loadCartItems()).reduce(function (s, i) { return s + (i.price || 0) * (i.qty || 0); }, 0); }
  function cartCountItems(items) { return (items || loadCartItems()).reduce(function (s, i) { return s + (i.qty || 0); }, 0); }
  function addCartItem(item) {
    var items = loadCartItems();
    item = normalizeItem(item);
    if (!item) return "";
    var found = null;
    for (var i = 0; i < items.length; i++) if (items[i].key === item.key) { found = items[i]; break; }
    if (found) found.qty = Math.min(10, found.qty + item.qty);
    else items.push(item);
    saveCartItems(items);
    return item.key;
  }
  function updateCartQty(key, qty) {
    var items = loadCartItems();
    for (var i = 0; i < items.length; i++) if (items[i].key === key) items[i].qty = Math.max(1, Math.min(10, Math.floor(Number(qty) || 1)));
    saveCartItems(items);
  }
  function removeCartItem(key) { saveCartItems(loadCartItems().filter(function (i) { return i.key !== key; })); }
  function clearCart() { saveCartItems([]); }
  function updateBadge() {
    var b = document.getElementById("cartCount"); if (!b) return;
    var n = cartCountItems();
    b.textContent = n; b.hidden = n === 0;
    var link = b.closest("a");
    if (link) link.setAttribute("aria-label", n ? "Cart " + n + (n === 1 ? " item" : " items") : "Cart");
  }
  function refreshCartUI() { updateBadge(); renderCartPage(); renderMiniCart(); }
  window.AF_CART = {
    items: loadCartItems, save: saveCartItems, add: addCartItem, updateQty: updateCartQty,
    remove: removeCartItem, clear: clearCart, subtotal: cartSubtotal, count: cartCountItems,
    keyFor: cartKeyFor, priceHtml: priceHtml, fmt: fmtMoney, rootPrefix: rootPrefix, refresh: refreshCartUI
  };
  window.addEventListener("storage", function (e) { if (e.key === CART_KEY) refreshCartUI(); });
  function attrsLine(it) {
    var a = it.attrs || {}, parts = [];
    var size = a.size || a.Size, color = a.color || a.Color || a.colour || a.Colour;
    if (size) parts.push("Size: " + size);
    if (color) parts.push("Color: " + color);
    Object.keys(a).forEach(function (k) {
      var lk = k.toLowerCase();
      if (lk === "size" || lk === "color" || lk === "colour") return;
      if (a[k]) parts.push(k + ": " + a[k]);
    });
    if (parts.length) return parts.join(" • ");
    return it.option || "";
  }
  /* ----- Mini cart drawer (official "Your cart" drawer) ----- */
  var miniDrawer = document.getElementById("miniDrawer"), miniOverlay = document.getElementById("miniOverlay");
  var latestKey = null, miniLastFocus = null;
  function renderMiniCart() {
    if (!miniDrawer) return;
    var items = loadCartItems();
    var sub = document.getElementById("miniSubtitle"), content = document.getElementById("miniContent");
    var btnCo = document.getElementById("miniCheckout"), btnVc = document.getElementById("miniViewCart");
    if (sub) sub.textContent = items.length ? (items.length + " item" + (items.length === 1 ? "" : "s") + " in cart") : "Cart is empty";
    if (btnCo) btnCo.disabled = !items.length;
    if (btnVc) btnVc.disabled = !items.length;
    if (!content) return;
    if (!items.length) { content.innerHTML = '<div class="mini-empty">Your cart is empty.</div>'; return; }
    var ordered = items.slice();
    if (latestKey) {
      var li = -1;
      ordered.forEach(function (it, i) { if (it.key === latestKey) li = i; });
      if (li > 0) ordered.splice(0, 0, ordered.splice(li, 1)[0]);
    }
    var html = '<div class="mini-list">';
    ordered.forEach(function (it) {
      var line = (it.price || 0) * (it.qty || 0);
      html += '<div class="mini-row' + (it.key === latestKey ? " mini-latest" : "") + '" data-key="' + escHtml(it.key) + '">'
        + '<div class="mini-thumb">' + (it.image ? '<img src="' + rootPrefix() + escHtml(it.image) + '" alt="' + escHtml(it.title) + '">' : "") + "</div>"
        + '<div class="mini-info"><div class="mini-ptitle">' + escHtml(it.title) + "</div>"
        + (attrsLine(it) ? '<div class="mini-attrs">' + escHtml(attrsLine(it)) + "</div>" : "")
        + '<div class="mini-meta"><div class="mini-qtywrap">'
        + '<button type="button" class="mini-qty-btn" data-mini-dec aria-label="Decrease quantity"><svg viewBox="0 0 16 16" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M4 8h8"/></svg></button>'
        + '<input class="mini-qty-input" value="' + it.qty + '" readonly aria-label="Quantity">'
        + '<button type="button" class="mini-qty-btn" data-mini-inc aria-label="Increase quantity"><svg viewBox="0 0 16 16" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M4 8h8M8 4v8"/></svg></button></div>'
        + '<div class="mini-line-total">' + priceHtml(line, it.currency) + "</div></div>"
        + '<button type="button" class="mini-remove" data-mini-remove aria-label="Remove item" title="Remove">Remove</button>'
        + "</div></div>";
    });
    html += "</div>";
    html += '<div class="mini-summary"><div class="mini-sum-row"><span>Subtotal</span><span class="mini-sum-val">' + priceHtml(cartSubtotal(items)) + "</span></div>"
      + '<div class="mini-vat">Inclusive of VAT</div>'
      + '<div class="mini-trust-row" aria-hidden="true"><span>Free delivery &amp; installation</span><span class="mini-sep">•</span><span>Secure payments</span></div></div>';
    content.innerHTML = html;
  }
  function openMiniCart() {
    if (!miniDrawer) return;
    miniLastFocus = document.activeElement;
    renderMiniCart();
    miniDrawer.inert = false; miniDrawer.removeAttribute("inert");
    miniDrawer.classList.add("open"); miniDrawer.setAttribute("aria-hidden", "false");
    if (miniOverlay) { miniOverlay.hidden = false; requestAnimationFrame(function () { miniOverlay.classList.add("show"); }); }
    document.body.style.overflow = "hidden";
    var c = document.getElementById("miniClose"); if (c) setTimeout(function () { c.focus(); }, 0);
  }
  function closeMiniCart() {
    if (!miniDrawer) return;
    var restore = miniDrawer.contains(document.activeElement);
    miniDrawer.classList.remove("open"); miniDrawer.setAttribute("aria-hidden", "true"); miniDrawer.inert = true; miniDrawer.setAttribute("inert", "");
    if (miniOverlay) { miniOverlay.classList.remove("show"); miniOverlay.hidden = true; }
    document.body.style.overflow = "";
    if (restore && miniLastFocus && miniLastFocus.focus) miniLastFocus.focus();
  }
  if (miniDrawer) {
    var mc = document.getElementById("miniClose"); if (mc) mc.addEventListener("click", closeMiniCart);
    if (miniOverlay) miniOverlay.addEventListener("click", closeMiniCart);
    document.addEventListener("keydown", function (e) {
      if (!miniDrawer.classList.contains("open")) return;
      if (e.key === "Escape") { closeMiniCart(); return; }
      afTrapFocus(miniDrawer, e);
    });
    var mco = document.getElementById("miniCheckout"); if (mco) mco.addEventListener("click", function () { window.location.href = rootPrefix() + "checkout/"; });
    var mvc = document.getElementById("miniViewCart"); if (mvc) mvc.addEventListener("click", function () { window.location.href = rootPrefix() + "cart/"; });
    miniDrawer.addEventListener("click", function (e) {
      var row = closestEl(e.target, ".mini-row"); if (!row) return;
      var key = row.getAttribute("data-key");
      var items = loadCartItems(), cur = null, action = e.target.closest("[data-mini-inc], [data-mini-dec], [data-mini-remove]");
      items.forEach(function (i) { if (i.key === key) cur = i; });
      if (!action) return;
      if (action.hasAttribute("data-mini-inc")) { if (cur) updateCartQty(key, cur.qty + 1); }
      else if (action.hasAttribute("data-mini-dec")) { if (cur) updateCartQty(key, cur.qty - 1); }
      else if (action.hasAttribute("data-mini-remove")) { removeCartItem(key); }
      renderMiniCart(); renderCartPage();
      var focus = null;
      if (action.hasAttribute("data-mini-remove")) focus = document.getElementById("miniClose");
      else {
        Array.prototype.some.call(miniDrawer.querySelectorAll(".mini-row"), function (nextRow) {
          if (nextRow.getAttribute("data-key") !== key) return false;
          focus = nextRow.querySelector(action.hasAttribute("data-mini-inc") ? "[data-mini-inc]" : "[data-mini-dec]"); return true;
        });
      }
      if (focus) focus.focus();
    });
    renderMiniCart();
  }
  /* ----- Add to cart / Buy now (official PDP pathway) ----- */
  var lastAdd = null;
  document.addEventListener("click", function (e) {
    var btn = closestEl(e.target, "[data-add-to-cart]"); if (!btn) return;
    e.preventDefault();
    var scope = closestEl(btn, ".pd-page") || document;
    var qtyEl = scope.querySelector("#pdQty");
    var qty = qtyEl ? Math.max(1, Math.min(10, parseInt(qtyEl.value || "1", 10) || 1)) : 1;
    var sizeSel = scope.querySelector("#pdSize"), colorSel = scope.querySelector("#pdOption");
    var attrs = {};
    if (sizeSel && sizeSel.value) attrs.Size = sizeSel.value;
    if (colorSel && colorSel.value) attrs.Color = colorSel.value;
    var slug = btn.getAttribute("data-slug") || "";
    var variantId = (sizeSel ? sizeSel.value : "") + "|" + (colorSel ? colorSel.value : "");
    var actionKey = slug + "::" + variantId + "::" + qty;
    if (lastAdd && lastAdd.button === btn && lastAdd.key === actionKey && Date.now() - lastAdd.time < 700) return;
    lastAdd = { button: btn, key: actionKey, time: Date.now() };
    latestKey = addCartItem({
      productId: slug, slug: slug, title: btn.getAttribute("data-name") || "",
      sku: btn.getAttribute("data-sku") || "", price: parseFloat(btn.getAttribute("data-price")) || 0,
      compareAtPrice: btn.getAttribute("data-compare") ? parseFloat(btn.getAttribute("data-compare")) : null,
      qty: qty, image: btn.getAttribute("data-image") || "", currency: "AED",
      variantId: variantId || null, href: scope.getAttribute("data-path") || "", attrs: attrs
    });
    if (btn.hasAttribute("data-buy-now")) { window.location.href = rootPrefix() + "checkout/"; return; }
    openMiniCart();
  });
  updateBadge();
  /* ----- Cart page (official MY SHOPPING BAG) ----- */
  function renderCartPage() {
    var wrap = document.getElementById("cartItems"); if (!wrap) return;
    var items = loadCartItems();
    var empty = document.getElementById("cartEmpty");
    if (empty) empty.hidden = items.length > 0;
    var html = "";
    items.forEach(function (it) {
      var a = it.attrs || {};
      var meta = "";
      var color = a.color || a.Color || a.colour || a.Colour, size = a.size || a.Size;
      if (color) meta += '<span><span class="cart-meta-key">Color:</span> <span class="cart-meta-val">' + escHtml(color) + "</span></span>";
      if (size) meta += '<span><span class="cart-meta-val">' + escHtml(size) + "</span></span>";
      Object.keys(a).forEach(function (k) {
        var lk = k.toLowerCase();
        if (lk === "size" || lk === "color" || lk === "colour") return;
        if (a[k]) meta += "<span>" + escHtml(k.charAt(0).toUpperCase() + k.slice(1) + ":") + ' <span class="cart-meta-val">' + escHtml(a[k]) + "</span></span>";
      });
      if (!meta && it.option) meta = '<span><span class="cart-meta-val">' + escHtml(it.option) + "</span></span>";
      html += '<div class="cart-item-card" data-key="' + escHtml(it.key) + '">'
        + (it.image ? '<img class="cart-item-thumb" src="' + rootPrefix() + escHtml(it.image) + '" alt="' + escHtml(it.title) + '" width="90" height="90">' : '<div class="cart-item-thumb"></div>')
        + '<div class="cart-item-main"><a class="cart-item-title" href="' + rootPrefix() + escHtml(it.href || it.slug) + '/">' + escHtml(it.title) + "</a>"
        + (meta ? '<div class="cart-meta-row">' + meta + "</div>" : "")
        + '<div class="cart-price-qty"><span class="cart-price">' + priceHtml(it.price, it.currency) + "</span>"
        + '<div class="cart-qtywrap"><button type="button" class="cart-qty-btn" data-cart-dec aria-label="Decrease quantity"><svg viewBox="0 0 16 16" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M4 8h8"/></svg></button><input class="cart-qty-input" value="' + it.qty + '" readonly aria-label="Quantity"><button type="button" class="cart-qty-btn" data-cart-inc aria-label="Increase quantity"><svg viewBox="0 0 16 16" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M4 8h8M8 4v8"/></svg></button></div>'
        + '<button type="button" class="cart-remove-icon" data-cart-remove aria-label="Remove item" title="Remove"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M3 6h18M8 6V4a1 1 0 0 1 1-1h6a1 1 0 0 1 1 1v2m2 0v14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V6"/></svg></button>'
        + "</div></div></div>";
    });
    wrap.innerHTML = html;
    var total = cartSubtotal(items);
    var sub = document.getElementById("cartSubtotal"), tot = document.getElementById("cartTotal");
    if (sub) sub.textContent = fmtMoney(total);
    if (tot) tot.innerHTML = priceHtml(total);
  }
  if (document.getElementById("cartItems")) renderCartPage();
  document.addEventListener("click", function (e) {
    var inc = closestEl(e.target, "[data-cart-inc]"), dec = closestEl(e.target, "[data-cart-dec]"), rem = closestEl(e.target, "[data-cart-remove]");
    if (!inc && !dec && !rem) return;
    var card = closestEl(e.target, ".cart-item-card"); if (!card) return;
    var key = card.getAttribute("data-key");
    var items = loadCartItems(), cur = null;
    items.forEach(function (i) { if (i.key === key) cur = i; });
    if (!cur) return;
    if (inc) updateCartQty(key, cur.qty + 1);
    else if (dec) updateCartQty(key, cur.qty - 1);
    else if (rem) removeCartItem(key);
    renderCartPage(); renderMiniCart();
  });

  /* ----- Product gallery + lightbox ----- */
  var stage = document.getElementById("pdStage");
  if (stage) {
    var mainImg = document.getElementById("pdMainImg");
    var thumbs = Array.prototype.slice.call(document.querySelectorAll(".pd-thumb"));
    var lb = document.getElementById("pdLightbox");
    var lbImg = lb ? lb.querySelector("img") : null;
    var lbCount = lb ? lb.querySelector(".pd-lb-count") : null;
    var slides = thumbs.length ? thumbs.map(function (t) { return t.getAttribute("data-full"); }) : [mainImg.getAttribute("src")];
    var cur = 0;
    function show(i) {
      cur = ((i % slides.length) + slides.length) % slides.length;
      var src = slides[cur];
      if (lbImg) lbImg.src = src;
      if (mainImg.getAttribute("src") !== src) mainImg.src = src;
      thumbs.forEach(function (t, j) {
        t.classList.toggle("active", j === cur);
        if (j === cur) t.setAttribute("aria-current", "true"); else t.removeAttribute("aria-current");
      });
      if (lbCount) lbCount.textContent = (cur + 1) + " / " + slides.length;
    }
    thumbs.forEach(function (t, j) { t.addEventListener("click", function () { show(j); }); });
    var prevB = stage.querySelector(".pd-prev"), nextB = stage.querySelector(".pd-next");
    if (prevB) prevB.addEventListener("click", function (e) { e.stopPropagation(); show(cur - 1); });
    if (nextB) nextB.addEventListener("click", function (e) { e.stopPropagation(); show(cur + 1); });
    stage.addEventListener("keydown", function (e) {
      if (e.key === "ArrowLeft") show(cur - 1);
      if (e.key === "ArrowRight") show(cur + 1);
      if (e.key === "Enter" && e.target === stage) openLb();
    });
    function openLb() {
      if (!lb) return;
      lb.hidden = false; document.body.style.overflow = "hidden"; show(cur);
      var c = lb.querySelector(".pd-lb-close"); if (c) c.focus();
    }
    function closeLb() {
      if (!lb) return;
      lb.hidden = true; document.body.style.overflow = ""; stage.focus();
    }
    if (mainImg) mainImg.addEventListener("click", openLb);
    var exp = stage.querySelector(".pd-expand");
    if (exp) exp.addEventListener("click", function (e) { e.stopPropagation(); openLb(); });
    if (lb) {
      lb.querySelector(".pd-lb-close").addEventListener("click", closeLb);
      lb.querySelector(".pd-lb-prev").addEventListener("click", function () { show(cur - 1); });
      lb.querySelector(".pd-lb-next").addEventListener("click", function () { show(cur + 1); });
      lb.addEventListener("click", function (e) { if (e.target === lb) closeLb(); });
      document.addEventListener("keydown", function (e) {
        if (lb.hidden) return;
        if (e.key === "Escape") closeLb();
        if (e.key === "ArrowLeft") show(cur - 1);
        if (e.key === "ArrowRight") show(cur + 1);
        afTrapFocus(lb, e);
      });
    }
    show(0);
  }

  /* ----- Tabs ----- */
  var tabs = document.getElementById("pdTabs");
  if (tabs) {
    tabs.classList.add("pd-js");
    var tabBtns = Array.prototype.slice.call(tabs.querySelectorAll('[role="tab"]'));
    function activate(btn) {
      tabBtns.forEach(function (b) {
        var sel = b === btn;
        b.classList.toggle("active", sel);
        b.setAttribute("aria-selected", sel ? "true" : "false");
        b.tabIndex = sel ? 0 : -1;
        var panel = document.getElementById(b.getAttribute("aria-controls"));
        if (panel) { panel.classList.toggle("active", sel); panel.hidden = !sel; }
      });
    }
    tabBtns.forEach(function (b, i) {
      b.addEventListener("click", function () { activate(b); });
      b.addEventListener("keydown", function (e) {
        if (e.key === "ArrowRight" || e.key === "ArrowLeft") {
          var n = tabBtns[(i + (e.key === "ArrowRight" ? 1 : -1) + tabBtns.length) % tabBtns.length];
          activate(n); n.focus();
        }
      });
    });
    if (tabBtns.length) activate(tabBtns[0]);
  }

  /* ----- Quantity + WhatsApp message ----- */
  var qInput = document.getElementById("pdQty");
  var qMinus = document.getElementById("pdQtyMinus"), qPlus = document.getElementById("pdQtyPlus");
  var optSels = document.querySelectorAll("select[data-opt]");
  var waBtn = document.querySelector("[data-wa]");

  /* ----- Branded, keyboard-accessible product option selectors ----- */
  var optionClosers = [], optionSyncers = [], optionVariantPrices = {};
  var optionPage = document.querySelector(".pd-page");
  var optionPath = optionPage ? optionPage.getAttribute("data-path") || "" : "";
  var bedSize = /(?:^|\/)(?:beds?|kids-bed|bunk-beds|daybeds|bedroom-sets|mattresses)(?:\/|$)/i.test(optionPath);
  if (optionPage) { try { optionVariantPrices = JSON.parse(optionPage.getAttribute("data-variant-map") || "{}"); } catch (e) {} }
  function optionDetails(select, option) {
    var value = option.value || option.textContent.trim();
    var name = value, detail = option.getAttribute("data-detail") || "";
    if (select.id === "pdSize") {
      var dining = /(?:^|\/)dining-sets(?:\/|$)/i.test(optionPath) && value.match(/^(?:Dining\s+Set\s*:?\s*)?1\s*\+\s*(\d+)(?:\s*Seater)?$/i);
      var parts = value.match(/^(.+?)\s*[-–—]\s*(\d.*)$/);
      if (dining) { name = dining[1] + " Seater"; detail = "1 table + " + dining[1] + " seats"; }
      else if (parts) { name = parts[1].trim(); detail = parts[2].trim().replace(/\s*[x×]\s*/gi, " × "); }
    }
    var price = option.getAttribute("data-price"), other = document.getElementById(select.id === "pdSize" ? "pdOption" : "pdSize");
    var otherValue = other ? other.value : "", variantKey = select.id === "pdSize" ? value + "|" + otherValue : otherValue + "|" + value;
    if (Object.prototype.hasOwnProperty.call(optionVariantPrices, variantKey) && optionVariantPrices[variantKey] !== null && optionVariantPrices[variantKey] !== undefined) price = optionVariantPrices[variantKey];
    if (price !== null && price !== "" && isFinite(Number(price))) {
      price = "AED " + Number(price).toLocaleString("en-US", { minimumFractionDigits: 0, maximumFractionDigits: 2 });
    } else { price = ""; }
    return { name: name, detail: detail, price: price };
  }
  function enhanceOptions(selects) {
    Array.prototype.forEach.call(selects, function (select, index) {
      var wrap = select.closest(".pd-option-wrap");
      var nativeLabel = select.closest("label");
      if (!wrap || !nativeLabel || wrap.classList.contains("is-enhanced") || !select.options.length) return;
      var labelText = Array.prototype.filter.call(nativeLabel.childNodes, function (node) { return node.nodeType === 3; }).map(function (node) { return node.textContent; }).join(" ").trim();
      if (!labelText) labelText = select.id === "pdSize" ? "Size" : "Color / Finish";
      var key = select.id || "pdOption" + index;
      var field = document.createElement("div"); field.className = "pd-option-field";
      var title = document.createElement("span"); title.className = "pd-option-label"; title.id = key + "-label"; title.textContent = labelText;
      var trigger = document.createElement("button"); trigger.type = "button"; trigger.className = "pd-option-trigger";
      trigger.setAttribute("role", "combobox"); trigger.setAttribute("aria-haspopup", "listbox"); trigger.setAttribute("aria-expanded", "false");
      trigger.setAttribute("aria-controls", key + "-options"); trigger.setAttribute("aria-autocomplete", "none");
      var icon = document.createElement("span"); icon.className = "pd-option-icon"; icon.setAttribute("aria-hidden", "true");
      icon.innerHTML = select.id === "pdSize" && bedSize
        ? '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M3 18v-7a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v7M3 15h18M5 9V6a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v3M3 18v2m18-2v2"/></svg>'
        : select.id === "pdSize"
          ? '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="7" width="18" height="10" rx="2" transform="rotate(-35 12 12)"/><path d="m8 9 1.5 2m2-4 1.5 2m2-4 1.5 2"/></svg>'
          : '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3a9 9 0 1 0 0 18h1a2 2 0 0 0 1.5-3.3 1.5 1.5 0 0 1 1.2-2.5H17a4 4 0 0 0 4-4c0-4.4-4-8.2-9-8.2Z"/><path d="M7.5 10h.01M10 6.8h.01M14 6.8h.01M17 10h.01" stroke-width="3"/></svg>';
      var value = document.createElement("span"); value.className = "pd-option-value"; value.id = key + "-value";
      var valueName = document.createElement("strong"); var valueDetail = document.createElement("small");
      value.appendChild(valueName); value.appendChild(valueDetail);
      var valuePrice = document.createElement("span"); valuePrice.className = "pd-option-price"; valuePrice.id = key + "-price";
      var chevron = document.createElement("span"); chevron.className = "pd-option-chevron"; chevron.setAttribute("aria-hidden", "true");
      chevron.innerHTML = '<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m5 7.5 5 5 5-5"/></svg>';
      trigger.appendChild(icon); trigger.appendChild(value); trigger.appendChild(valuePrice); trigger.appendChild(chevron);
      trigger.setAttribute("aria-labelledby", title.id + " " + value.id + " " + valuePrice.id);
      var menu = document.createElement("div"); menu.className = "pd-option-menu"; menu.id = key + "-options"; menu.hidden = true;
      menu.setAttribute("role", "listbox"); menu.setAttribute("aria-labelledby", title.id);
      var rows = [];
      Array.prototype.forEach.call(select.options, function (option, optionIndex) {
        var data = optionDetails(select, option);
        var row = document.createElement("div"); row.className = "pd-option-row"; row.id = key + "-option-" + optionIndex;
        row.setAttribute("role", "option"); row.setAttribute("aria-selected", "false"); row.tabIndex = -1;
        row.dataset.value = option.value;
        if (option.disabled) row.setAttribute("aria-disabled", "true");
        var main = document.createElement("span"); main.className = "pd-option-row-main";
        var name = document.createElement("strong"); name.textContent = data.name; main.appendChild(name);
        if (data.detail) { var detail = document.createElement("small"); detail.textContent = data.detail; main.appendChild(detail); }
        var price = document.createElement("span"); price.className = "pd-option-row-price"; price.textContent = data.price;
        var check = document.createElement("span"); check.className = "pd-option-check"; check.setAttribute("aria-hidden", "true"); check.textContent = "✓";
        row.appendChild(main); row.appendChild(price); row.appendChild(check); menu.appendChild(row); rows.push(row);
        row.addEventListener("pointermove", function (e) { if (!option.disabled && !menu.hidden && (e.movementX || e.movementY)) setActive(optionIndex, false); });
        row.addEventListener("click", function () { if (!option.disabled) choose(optionIndex); });
      });
      field.appendChild(trigger); field.appendChild(menu); wrap.appendChild(title); wrap.appendChild(field);
      wrap.classList.add("is-enhanced"); nativeLabel.setAttribute("aria-hidden", "true"); select.setAttribute("aria-hidden", "true"); select.tabIndex = -1;
      var active = Math.max(0, select.selectedIndex), open = false, search = "", searchTimer;
      function sync() {
        var selected = Math.max(0, select.selectedIndex), data = optionDetails(select, select.options[selected]);
        valueName.textContent = data.name; valueDetail.textContent = data.detail; valueDetail.hidden = !data.detail; valuePrice.textContent = data.price; valuePrice.hidden = !data.price;
        rows.forEach(function (row, i) {
          var current = i === selected, rowData = optionDetails(select, select.options[i]);
          row.classList.toggle("is-selected", current); row.setAttribute("aria-selected", current ? "true" : "false");
          row.querySelector(".pd-option-row-price").textContent = rowData.price;
        });
        active = selected;
        if (open) setActive(active, false);
      }
      function setActive(i, scroll) {
        if (!rows[i] || select.options[i].disabled) return;
        active = i;
        rows.forEach(function (row, n) { row.classList.toggle("is-active", n === i); });
        trigger.setAttribute("aria-activedescendant", rows[i].id);
        if (scroll) {
          var row = rows[i], rowTop = row.offsetTop - menu.offsetTop, rowBottom = rowTop + row.offsetHeight;
          if (rowTop < menu.scrollTop) menu.scrollTop = rowTop;
          else if (rowBottom > menu.scrollTop + menu.clientHeight) menu.scrollTop = rowBottom - menu.clientHeight;
        }
      }
      function position() {
        if (!open) return;
        var rect = trigger.getBoundingClientRect(), viewport = window.visualViewport ? window.visualViewport.height + window.visualViewport.offsetTop : window.innerHeight;
        var header = document.getElementById("siteHeader"), top = header ? Math.max(0, header.getBoundingClientRect().bottom) : 0;
        var sticky = document.querySelector(".pd-bar.show");
        if (sticky && sticky.getBoundingClientRect().height && sticky.getBoundingClientRect().top < viewport) viewport = sticky.getBoundingClientRect().top;
        var below = Math.max(0, viewport - rect.bottom - 12), above = Math.max(0, rect.top - top - 12);
        var desired = Math.min(menu.scrollHeight, 300), up = below < Math.min(desired, 180) && above > below;
        field.classList.toggle("opens-up", up);
        menu.style.maxHeight = Math.max(72, Math.min(300, up ? above : below)) + "px";
      }
      function close(restore) {
        if (!open) return;
        open = false; menu.hidden = true; field.classList.remove("is-open"); trigger.setAttribute("aria-expanded", "false"); trigger.removeAttribute("aria-activedescendant");
        if (restore) trigger.focus();
      }
      function show() {
        if (open) return;
        optionClosers.forEach(function (fn) { fn(false); });
        open = true; menu.hidden = false; field.classList.add("is-open"); trigger.setAttribute("aria-expanded", "true"); setActive(Math.max(0, select.selectedIndex), false); position();
      }
      function choose(i) {
        if (select.options[i].disabled) return;
        select.selectedIndex = i; select.dispatchEvent(new Event("change", { bubbles: true })); sync(); close(true);
      }
      function move(direction) {
        var next = active;
        for (var n = 0; n < rows.length; n++) {
          next = (next + direction + rows.length) % rows.length;
          if (!select.options[next].disabled) { setActive(next, true); return; }
        }
      }
      function typeAhead(key) {
        search += key.toLowerCase(); clearTimeout(searchTimer); searchTimer = setTimeout(function () { search = ""; }, 650);
        for (var n = 0; n < rows.length; n++) {
          var i = (Math.max(0, active) + n + 1) % rows.length;
          if (!select.options[i].disabled && optionDetails(select, select.options[i]).name.toLowerCase().indexOf(search) === 0) { setActive(i, true); return; }
        }
      }
      trigger.addEventListener("click", function () { if (open) close(false); else show(); });
      trigger.addEventListener("keydown", function (e) {
        if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); if (!open) show(); else move(e.key === "ArrowDown" ? 1 : -1); }
        else if (e.key === "Home" || e.key === "End") { if (open) { e.preventDefault(); setActive(e.key === "Home" ? 0 : rows.length - 1, true); } }
        else if (e.key === "Enter" || e.key === " ") { if (open) { e.preventDefault(); choose(active); } }
        else if (e.key === "Escape" && open) { e.preventDefault(); e.stopPropagation(); close(true); }
        else if (e.key === "Tab" && open) close(false);
        else if (e.key.length === 1 && !e.ctrlKey && !e.metaKey && !e.altKey) { e.preventDefault(); if (!open) show(); typeAhead(e.key); }
      });
      document.addEventListener("pointerdown", function (e) { if (open && !field.contains(e.target)) close(false); });
      window.addEventListener("resize", position);
      window.addEventListener("scroll", position, true);
      select.addEventListener("change", function () { optionSyncers.forEach(function (fn) { fn(); }); });
      optionClosers.push(close); optionSyncers.push(sync); sync();
    });
  }
  enhanceOptions(optSels);

  function waUpdate() {
    if (!waBtn) return;
    var msg = waBtn.getAttribute("data-wa-base") || "";
    var oval = [];
    optSels.forEach(function (s) { if (s.value) oval.push(s.value); });
    if (oval.length) msg += " Options: " + oval.join("; ") + ".";
    if (qInput) msg += " Quantity: " + (qInput.value || "1") + ".";
    waBtn.href = "https://wa.me/971800274427?text=" + encodeURIComponent(msg);
  }
  /* ----- Variant price: dropdown selection drives displayed/cart price ----- */
  var pdSection = document.querySelector(".pd-page");
  function pdPriceUpdate() {
    if (!pdSection || !optSels.length) return;
    var vmap = {}, cmap = {};
    try { vmap = JSON.parse(pdSection.getAttribute("data-variant-map") || "{}"); } catch (e) {}
    try { cmap = JSON.parse(pdSection.getAttribute("data-compare-map") || "{}"); } catch (e) {}
    if (!Object.keys(vmap).length) return;
    var sizeSel = document.getElementById("pdSize");
    var colorSel = document.getElementById("pdOption");
    var sv = sizeSel ? sizeSel.value : "", cv = colorSel ? colorSel.value : "";
    var price = vmap[sv + "|" + cv] || vmap[sv + "|"] || vmap["|" + cv] || null;
    if (!price) return;
    var priceEl = pdSection.querySelector(".pd-price");
    if (priceEl) priceEl.innerHTML = '<span class="aed">AED</span> ' + fmtMoney(price);
    pdSection.querySelectorAll("[data-add-to-cart]").forEach(function (b) { b.setAttribute("data-price", String(price)); });
    pdSection.setAttribute("data-price", String(price));
    var barPrice = pdSection.querySelector(".pd-bar-price");
    if (barPrice) barPrice.textContent = "AED " + fmtMoney(price) + " \u00b7 Made to order";
    var inst = pdSection.querySelector(".pd-install strong");
    if (inst) inst.textContent = "AED " + fmtMoney(Math.round(price / 12));
    if (Object.keys(cmap).length) {
      var comp = cmap[sv + "|" + cv] || cmap[sv + "|"] || cmap["|" + cv] || null;
      var discEl = pdSection.querySelector(".pd-discount");
      if (comp && comp > price) {
        if (!discEl) {
          discEl = document.createElement("p");
          discEl.className = "pd-discount";
          if (priceEl) priceEl.after(discEl);
        }
        discEl.innerHTML = "<s>AED " + fmtMoney(comp) + '</s><span class="pd-save">Save ' + Math.round((1 - price / comp) * 100) + "%</span>";
        discEl.hidden = false;
      } else if (discEl) {
        discEl.hidden = true;
      }
    }
  }
  if (qInput) {
    if (qMinus) qMinus.addEventListener("click", function () { qInput.value = Math.max(1, (parseInt(qInput.value || "1", 10) || 1) - 1); waUpdate(); });
    if (qPlus) qPlus.addEventListener("click", function () { qInput.value = Math.min(10, (parseInt(qInput.value || "1", 10) || 1) + 1); waUpdate(); });
    qInput.addEventListener("change", function () {
      var v = parseInt(qInput.value || "1", 10);
      if (isNaN(v) || v < 1) v = 1; if (v > 10) v = 10;
      qInput.value = v; waUpdate();
    });
  }
  optSels.forEach(function (s) { s.addEventListener("change", function () { pdPriceUpdate(); waUpdate(); }); });
  waUpdate();
  pdPriceUpdate();

  /* ----- Copy link ----- */
  var copyBtn = document.querySelector("[data-copy-link]");
  if (copyBtn) copyBtn.addEventListener("click", function () {
    var url = location.href.split("#")[0], old = copyBtn.textContent;
    function done() { copyBtn.textContent = "Link copied ✓"; setTimeout(function () { copyBtn.textContent = old; }, 1600); }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(url).then(done, function () {});
    } else {
      var ta = document.createElement("textarea"); ta.value = url; document.body.appendChild(ta); ta.select();
      try { document.execCommand("copy"); } catch (e) {}
      ta.remove(); done();
    }
  });

  /* ----- Sticky bar (desktop) ----- */
  var buyBox = document.getElementById("pdBuyBox"), stickyBar = document.getElementById("pdStickyBar");
  if (buyBox && stickyBar && "IntersectionObserver" in window) {
    var ob = new IntersectionObserver(function (entries) {
      entries.forEach(function (x) {
        var _sh = !x.isIntersecting && x.boundingClientRect.top < 0;
        stickyBar.classList.toggle("show", _sh);
        if (window.matchMedia("(max-width: 768px)").matches) {
          if (_sh) document.body.setAttribute("data-pdpbar", "1"); else document.body.removeAttribute("data-pdpbar");
        }
      });
    }, { threshold: 0 });
    ob.observe(buyBox);
  }

  /* ----- Recently viewed ----- */
  var pageSec = document.querySelector(".pd-page");
  if (pageSec) {
    var RKEY = "af_recent_v1";
    function loadR() {
      try {
        var stored = JSON.parse(localStorage.getItem(RKEY));
        return Array.isArray(stored) ? stored.filter(function (x) { return x && typeof x === "object" && typeof x.slug === "string" && typeof x.name === "string"; }).map(function (x) {
          return { slug: x.slug.slice(0, 150), path: afSafeLocalPath(x.path), name: x.name.slice(0, 200), image: afSafeLocalPath(x.image), price: Number(x.price) || 0, priceHigh: Number(x.priceHigh) || 0 };
        }).filter(function (x) { return x.path; }) : [];
      } catch (e) { return []; }
    }
    var curItem = {
      slug: pageSec.getAttribute("data-slug"), path: pageSec.getAttribute("data-path"),
      name: pageSec.getAttribute("data-name"), image: pageSec.getAttribute("data-image"),
      price: pageSec.getAttribute("data-price"),
      priceHigh: pageSec.getAttribute("data-price-high")
    };
    var previous = loadR().filter(function (x) { return x.slug !== curItem.slug; });
    var grid = document.getElementById("recentGrid"), sec = document.getElementById("recentSection");
    if (grid && sec && previous.length) {
      var pre = sec.getAttribute("data-prefix") || "";
      grid.innerHTML = previous.slice(0, 4).map(function (x) {
        return '<article class="card"><a href="' + pre + escHtml(x.path) + '/"><img src="' + pre + escHtml(x.image) + '" alt="' + escHtml(x.name) + '" width="600" height="450" loading="lazy" decoding="async"></a>'
          + '<h3><a href="' + pre + escHtml(x.path) + '/">' + escHtml(x.name) + "</a></h3>"
          + '<p class="price">' + ((parseFloat(x.priceHigh) || 0) > (parseFloat(x.price) || 0) ? '<span class="from">From</span> ' : '') + '<span class="aed">AED</span> ' + fmtMoney(parseFloat(x.price) || 0) + "</p></article>";
      }).join("");
      sec.hidden = false;
    }
    var nextList = [curItem].concat(previous).slice(0, 8);
    try { localStorage.setItem(RKEY, JSON.stringify(nextList)); } catch (e) {}
  }
})();

/* Homepage hero slider (official 3-second rotation, with pause and data-saving). */
(function () {
  var slider = document.querySelector(".home-slider");
  if (!slider) return;
  var slides = Array.prototype.slice.call(slider.querySelectorAll(".hs-slide"));
  var dots = Array.prototype.slice.call(slider.querySelectorAll(".hs-dot"));
  var pause = slider.querySelector(".hs-pause");
  if (slides.length < 2) return;
  var cur = 0, timer = null, paused = false;
  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var connection = navigator.connection || navigator.mozConnection || navigator.webkitConnection;
  var saveData = connection && (connection.saveData || /(^|-)2g$/.test(connection.effectiveType || ""));
  var video = slider.querySelector("video");
  if (video && (reduce || saveData)) { video.autoplay = false; video.removeAttribute("autoplay"); video.pause(); }
  function show(i) {
    cur = ((i % slides.length) + slides.length) % slides.length;
    slides.forEach(function (s, j) { s.classList.toggle("is-active", j === cur); s.setAttribute("aria-hidden", j === cur ? "false" : "true"); s.tabIndex = j === cur ? 0 : -1; });
    dots.forEach(function (d, j) { d.classList.toggle("is-active", j === cur); d.setAttribute("aria-pressed", j === cur ? "true" : "false"); d.tabIndex = j === cur ? 0 : -1; });
    if (video) {
      if (cur !== 0 || paused || reduce || saveData) video.pause();
      else if (video.paused) video.play().catch(function () {});
    }
  }
  function play() { if (paused || timer) return; timer = setInterval(function () { show(cur + 1); }, 3000); }
  function stop() { if (timer) { clearInterval(timer); timer = null; } }
  function setPaused(value) {
    paused = value;
    if (pause) { pause.textContent = value ? "Play" : "Pause"; pause.setAttribute("aria-label", value ? "Play slideshow" : "Pause slideshow"); pause.setAttribute("aria-pressed", value ? "true" : "false"); }
    if (value) { stop(); if (video) video.pause(); }
    else { play(); if (video && !saveData && cur === 0) video.play().catch(function () {}); }
  }
  dots.forEach(function (d, j) {
    d.addEventListener("click", function () { show(j); stop(); play(); });
    d.addEventListener("keydown", function (e) {
      if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
      e.preventDefault(); var next = (j + (e.key === "ArrowRight" ? 1 : -1) + dots.length) % dots.length; show(next); dots[next].focus();
    });
  });
  if (pause) pause.addEventListener("click", function () { setPaused(!paused); });
  slider.addEventListener("mouseenter", stop);
  slider.addEventListener("mouseleave", function () { if (!slider.contains(document.activeElement)) play(); });
  slider.addEventListener("focusin", stop);
  slider.addEventListener("focusout", function (e) { if (!slider.contains(e.relatedTarget) && !slider.matches(":hover")) play(); });
  show(0); if (reduce) setPaused(true); else play();
})();

/* External videos load only after an explicit click. */
(function () {
  document.querySelectorAll("[data-video-src]").forEach(function (button) {
    button.addEventListener("click", function () {
      var frame = button.parentElement.querySelector("iframe"), src = button.getAttribute("data-video-src");
      if (!frame || !src) return;
      try { var url = new URL(src); if (url.protocol !== "https:" || ["www.youtube.com", "www.youtube-nocookie.com"].indexOf(url.hostname) < 0) return; } catch (e) { return; }
      frame.src = src; frame.hidden = false; button.hidden = true;
    });
  });
})();

/* ---------- Deals explorer: filters + search + sort (/asghar-deal/) ---------- */
(function () {
  "use strict";
  var grid = document.getElementById("dealGrid");
  if (!grid) return;
  var cards = Array.prototype.slice.call(grid.querySelectorAll(".deal-card"));
  var btns = Array.prototype.slice.call(document.querySelectorAll(".deal-filter"));
  var sortSel = document.getElementById("dealSort");
  var search = document.getElementById("dealSearch");
  var empty = document.getElementById("dealEmpty");
  if (!cards.length) return;
  var navType = "";
  try { var _nt2 = performance.getEntriesByType && performance.getEntriesByType("navigation")[0]; navType = _nt2 ? _nt2.type : ""; } catch (e) {}
  var lsKey = "af_deals_" + window.location.pathname;
  var savedState = {};
  if (navType === "back_forward" || navType === "reload") {
    try { savedState = JSON.parse(sessionStorage.getItem(lsKey)) || {}; } catch (e) {}
  }
  var state = { f: savedState.f || "all", q: savedState.q || "", sort: savedState.sort || "discount" };
  function num(c, attr) { var v = parseFloat(c.getAttribute(attr)); return isNaN(v) ? 0 : v; }
  function apply() {
    try { sessionStorage.setItem(lsKey, JSON.stringify(state)); } catch (e) {}
    var visible = cards.filter(function (c) {
      var tags = (c.getAttribute("data-tags") || "").split(" ");
      var okF = state.f === "all" || tags.indexOf(state.f) !== -1;
      var okQ = !state.q || (c.getAttribute("data-name") || "").toLowerCase().indexOf(state.q) !== -1;
      return okF && okQ;
    });
    var ordered = cards.slice();
    if (state.sort === "price-asc") ordered.sort(function (a, b) { return num(a, "data-price") - num(b, "data-price"); });
    else if (state.sort === "price-desc") ordered.sort(function (a, b) { return num(b, "data-price") - num(a, "data-price"); });
    else if (state.sort === "save") ordered.sort(function (a, b) { return num(b, "data-save") - num(a, "data-save") || num(b, "data-pct") - num(a, "data-pct"); });
    else if (state.sort === "name") ordered.sort(function (a, b) { return (a.getAttribute("data-name") || "").localeCompare(b.getAttribute("data-name") || ""); });
    else ordered.sort(function (a, b) { return num(b, "data-pct") - num(a, "data-pct") || num(b, "data-save") - num(a, "data-save"); });
    ordered.forEach(function (c) { grid.appendChild(c); });
    cards.forEach(function (c) { c.style.display = "none"; });
    visible.forEach(function (c) { c.style.display = ""; });
    if (empty) empty.hidden = visible.length > 0;
  }
  function setFilter(f) {
    state.f = f;
    btns.forEach(function (b) { b.classList.toggle("active", b.getAttribute("data-filter") === f); });
    apply();
  }
  btns.forEach(function (b) {
    b.addEventListener("click", function () { setFilter(b.getAttribute("data-filter")); });
  });
  document.querySelectorAll("[data-goto-filter]").forEach(function (el) {
    el.addEventListener("click", function () { setFilter(el.getAttribute("data-goto-filter")); });
  });
  if (sortSel) sortSel.addEventListener("change", function () { state.sort = sortSel.value; apply(); });
  if (search) search.addEventListener("input", function () { state.q = search.value.trim().toLowerCase(); apply(); });
  btns.forEach(function (b) { b.classList.toggle("active", b.getAttribute("data-filter") === state.f); });
  if (sortSel) sortSel.value = state.sort;
  if (search) search.value = state.q;
  apply();
})();

/* ---------- Back buttons + scroll restoration: return to the same place ---------- */
(function () {
  "use strict";
  document.addEventListener("click", function (e) {
    var b = e.target.closest ? e.target.closest("[data-back]") : null;
    if (!b) return;
    e.preventDefault();
    var sameSite = true;
    if (document.referrer) {
      try { sameSite = new URL(document.referrer).origin === window.location.origin; } catch (e) { sameSite = false; }
    }
    if (window.history.length > 1 && sameSite) window.history.back();
    else window.location.href = b.getAttribute("data-fallback") || "/";
  });
  try { if ("scrollRestoration" in history) history.scrollRestoration = "manual"; } catch (e) {}
  var KEY = "af_scroll_" + window.location.pathname;
  var navType = "";
  try { var nt = performance.getEntriesByType && performance.getEntriesByType("navigation")[0]; navType = nt ? nt.type : ""; } catch (e) {}
  function savedY() {
    try { return parseInt(sessionStorage.getItem(KEY) || "0", 10) || 0; } catch (e) { return 0; }
  }
  var timer = null, userScrolled = false;
  function saveY() { try { sessionStorage.setItem(KEY, String(window.scrollY)); } catch (e) {} }
  window.addEventListener("scroll", function () {
    if (timer) return;
    timer = setTimeout(function () { timer = null; saveY(); }, 120);
  }, { passive: true });
  window.addEventListener("wheel", function () { userScrolled = true; }, { passive: true });
  window.addEventListener("touchmove", function () { userScrolled = true; }, { passive: true });
  window.addEventListener("pagehide", saveY);
  function restore(ev) {
    if (window.location.hash) return;
    var fromBfcache = ev && ev.persisted;
    if (!fromBfcache && navType !== "back_forward" && navType !== "reload") return;
    if (userScrolled && !(ev && ev.type === "pageshow")) return;
    var y = savedY();
    if (y > 0) window.scrollTo(0, y);
  }
  window.addEventListener("pageshow", restore);
  window.addEventListener("load", restore);
})();

/* ============================================================
   Official pathways: newsletter, header search, search page,
   customization modal, checkout (added to match live store)
   ============================================================ */
function afEsc(s) {
  return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
    return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
  });
}
function afTrapFocus(container, e) {
  if (e.key !== "Tab") return;
  var focusable = Array.prototype.filter.call(container.querySelectorAll('a[href], button, input, select, textarea, [tabindex]'), function (el) {
    return el.tabIndex >= 0 && !el.disabled && el.getClientRects().length && !el.closest('[hidden], [inert], [aria-hidden="true"]');
  });
  if (!focusable.length) { e.preventDefault(); container.focus(); return; }
  var first = focusable[0], last = focusable[focusable.length - 1], active = document.activeElement;
  if (!container.contains(active) || (e.shiftKey && (active === first || active === container)) || (!e.shiftKey && active === last)) {
    e.preventDefault(); (e.shiftKey ? last : first).focus();
  }
}
function afMoney(n) {
  return Number(n || 0).toLocaleString("en-AE", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}
function afRoot() {
  return (document.body && document.body.getAttribute("data-root-prefix")) || "../";
}
function afIsGithubPages() { return window.location.hostname.toLowerCase().endsWith(".github.io"); }
function afIsSandbox() {
  var host = window.location.hostname.toLowerCase();
  return (document.body && document.body.getAttribute("data-preview") === "true") || host === "localhost" || host === "127.0.0.1" || host === "[::1]" || host.endsWith(".e2b.app") || afIsGithubPages() || window.location.protocol === "file:";
}
function afApi(path) { return afRoot() + "api/" + String(path || "").replace(/^\/+/, ""); }
function afData(id) {
  var el = document.getElementById(id);
  if (!el) return null;
  try { return JSON.parse(el.textContent || "null"); } catch (e) { return null; }
}
function afSafeLocalPath(value) {
  if (typeof value !== "string") return "";
  var raw = value.trim();
  if (raw.indexOf("//") === 0 || /%(2e|2f|5c|00|0a|0d)/i.test(raw)) return "";
  var path = raw.replace(/^\/+/, "");
  if (!path || /[\\:#?]/.test(path) || path.indexOf("//") >= 0 || path.split("/").some(function (part) { return part === ".." || part === "." || part.startsWith("."); })) return "";
  return path;
}
function afSandboxResponse(status, data) {
  if (typeof Response === "function") return new Response(JSON.stringify(data), { status: status, headers: { "Content-Type": "application/json" } });
  return { ok: status >= 200 && status < 300, status: status, json: function () { return Promise.resolve(data); } };
}
function afRequest(path, options) {
  options = options || {};
  var method = String(options.method || "GET").toUpperCase();
  if (afIsGithubPages() && method !== "GET") return Promise.resolve(afSandboxResponse(503, { ok: false, message: "This GitHub Pages sandbox does not send forms or create orders. No data was sent." }));
  if (afIsGithubPages() && String(path).indexOf("search/full") === 0) return Promise.resolve(afSandboxResponse(200, { ok: true, items: [] }));
  if (!options.credentials) options.credentials = "same-origin";
  if (!options.headers) options.headers = {};
  if (!options.headers.Accept) options.headers.Accept = "application/json";
  var controller = window.AbortController ? new AbortController() : null;
  if (controller) options.signal = controller.signal;
  var timer = setTimeout(function () { if (controller) controller.abort(); }, 12000);
  return fetch(afApi(path), options).finally(function () { clearTimeout(timer); });
}
function afJsonResponse(response) {
  return response.json().catch(function () { return {}; }).then(function (data) { return { ok: response.ok, status: response.status, data: data && typeof data === "object" ? data : {} }; });
}
function afValidEmail(value) { return value.length <= 254 && /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value); }
function afValidPhone(value) {
  var digits = value.replace(/\D/g, "");
  return /^[+\d\s().-]+$/.test(value) && digits.length >= 8 && digits.length <= 15;
}
if (afIsSandbox()) document.querySelectorAll("[data-sandbox-notice]").forEach(function (el) { el.hidden = false; });
function afTrustedPaymentUrl(provider, value) {
  try {
    var url = new URL(value, window.location.href);
    if (url.username || url.password) return false;
    if (afIsSandbox()) {
      var sandboxPath = new URL(afRoot() + "sandbox-payment/", window.location.href).pathname;
      return url.origin === window.location.origin && (url.pathname.indexOf("/sandbox-payment/") === 0 || url.pathname.indexOf(sandboxPath) === 0);
    }
    if (url.protocol !== "https:") return false;
    var domains = { tabby: ["tabby.ai"], tamara: ["tamara.co"], paypal: ["paypal.com"], ccavenue: ["ccavenue.com"] };
    return (domains[provider] || []).some(function (domain) { return url.hostname === domain || url.hostname.endsWith("." + domain); });
  } catch (e) { return false; }
}

/* ----- Newsletter signup (official footer pathway) ----- */
(function () {
  document.querySelectorAll(".nl-form").forEach(function (form) {
    var emailEl = form.querySelector(".nl-email"), agreeEl = form.querySelector(".nl-agree"),
      btn = form.querySelector(".nl-btn"), msg = form.querySelector(".af-nl-msg");
    var pending = false;
    if (msg) { msg.setAttribute("role", "status"); msg.setAttribute("aria-live", "polite"); }
    function showMsg(text, ok) {
      if (!msg) return;
      msg.textContent = text; msg.hidden = false; msg.classList.toggle("ok", !!ok);
    }
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      if (pending) return;
      var email = emailEl.value.trim();
      if (!email || !afValidEmail(email)) { showMsg("Please enter a valid email address.", false); emailEl.focus(); return; }
      if (!agreeEl.checked) { showMsg("Please agree to the terms to subscribe.", false); agreeEl.focus(); return; }
      pending = true; btn.disabled = true;
      var old = btn.textContent; btn.textContent = "PLEASE WAIT...";
      afRequest("newsletter/subscribe", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: email })
      }).then(afJsonResponse).then(function (res) {
        if (res.ok && res.data.ok !== false) { showMsg(res.data.message || "Subscribed!", true); emailEl.value = ""; agreeEl.checked = false; }
        else showMsg(res.data.message || "Could not subscribe. Please try again.", false);
      }).catch(function () { showMsg("Network error. Please try again.", false); })
        .finally(function () { pending = false; btn.disabled = false; btn.textContent = old; });
    });
  });
})();

/* ----- Header search: live suggestions + submit to /search/?q= (official pathway) ----- */
(function () {
  var slugMapCache = null;
  function slugMap() {
    var inline = afData("afSearchIndex");
    if (Array.isArray(inline)) {
      var local = {}; inline.forEach(function (p) { if (p && p.s) local[p.s] = p; });
      return Promise.resolve(local);
    }
    if (!slugMapCache) {
      slugMapCache = fetch(afRoot() + "assets/data/search-index.json", { cache: "force-cache" }).then(function (r) { if (!r.ok) throw new Error("index"); return r.json(); })
        .then(function (arr) {
          var m = {};
          if (Array.isArray(arr)) arr.forEach(function (p) { if (p && p.s && afSafeLocalPath(p.p)) m[p.s] = p; });
          return m;
        }).catch(function () { return {}; });
    }
    return slugMapCache;
  }
  function localSuggest(q) {
    return slugMap().then(function (m) {
      var terms = q.toLowerCase().split(/\s+/).filter(Boolean), out = [];
      Object.keys(m).forEach(function (k) {
        var p = m[k], hay = (p.n + " " + p.p + " " + p.s).toLowerCase().replace(/-/g, " ");
        if (out.length < 6 && terms.every(function (term) { return hay.indexOf(term) >= 0; })) out.push({ name: p.n, path: p.p, image: p.i, price: p.pr });
      });
      return out;
    });
  }
  function remoteSuggest(q) {
    return afRequest("search/full?s=" + encodeURIComponent(q) + "&page=1&perPage=6", { cache: "no-store" })
      .then(afJsonResponse).then(function (res) {
        if (!res.ok || !Array.isArray(res.data.items)) return [];
        return slugMap().then(function (m) {
          return res.data.items.map(function (it) { var p = m[it.slug]; return p ? { name: p.n, path: p.p, image: p.i, price: p.pr } : null; }).filter(Boolean).slice(0, 6);
        });
      });
  }
  function renderSuggest(box, items) {
    if (!box) return;
    if (!items.length) { box.hidden = true; box.innerHTML = ""; return; }
    box.innerHTML = items.map(function (it) {
      var path = afSafeLocalPath(it.path), image = afSafeLocalPath(it.image);
      if (!path) return "";
      return '<a class="hdr-suggest-item" href="' + afRoot() + afEsc(path) + '/">'
        + (image ? '<img src="' + afRoot() + afEsc(image) + '" alt="" width="44" height="44" loading="lazy">' : "")
        + '<span class="hdr-suggest-main"><span class="hdr-suggest-name">' + afEsc(it.name) + '</span>'
        + '<span class="hdr-suggest-price">AED ' + afMoney(it.price) + "</span></span></a>";
    }).join("");
    box.hidden = !box.children.length;
  }
  function bindSearch(input, box) {
    if (!input) return;
    var t = null, sequence = 0;
    if (box) { input.setAttribute("aria-controls", box.id); box.setAttribute("aria-label", "Search suggestions"); }
    input.addEventListener("input", function () {
      var q = input.value.trim(), current = ++sequence;
      clearTimeout(t);
      if (q.length < 2) { if (box) box.hidden = true; return; }
      t = setTimeout(function () {
        localSuggest(q).then(function (items) {
          if (current !== sequence || input.value.trim() !== q) return;
          if (items.length) { renderSuggest(box, items); return; }
          return remoteSuggest(q).then(function (remote) { if (current === sequence && input.value.trim() === q) renderSuggest(box, remote); }).catch(function () { if (current === sequence) renderSuggest(box, []); });
        });
      }, 180);
    });
    input.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && box) { box.hidden = true; return; }
      if (e.key === "ArrowDown" && box && !box.hidden) { var first = box.querySelector("a"); if (first) { e.preventDefault(); first.focus(); } }
    });
    if (box) box.addEventListener("keydown", function (e) {
      var links = Array.prototype.slice.call(box.querySelectorAll("a")), index = links.indexOf(document.activeElement);
      if (e.key === "Escape") { box.hidden = true; input.focus(); return; }
      if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); var next = index + (e.key === "ArrowDown" ? 1 : -1); if (next < 0) { input.focus(); return; } if (links[next]) links[next].focus(); }
    });
  }
  bindSearch(document.getElementById("hdrSearchInput"), document.getElementById("hdrSuggest"));
  bindSearch(document.getElementById("mSearchInput"), document.getElementById("mSuggest"));
  document.addEventListener("click", function (e) {
    if (!e.target.closest(".hdr-search, .m-search")) {
      document.querySelectorAll(".hdr-suggest").forEach(function (el) { el.hidden = true; });
    }
  });
  var mBtn = document.getElementById("hdrSearchBtn"), mPanel = document.getElementById("mobileSearch"), mClose = document.getElementById("mSearchClose");
  function openMobileSearch() {
    if (!mPanel) return;
    mPanel.hidden = false; document.body.style.overflow = "hidden";
    var i = document.getElementById("mSearchInput"); if (i) setTimeout(function () { i.focus(); }, 30);
  }
  function closeMobileSearch() {
    if (!mPanel || mPanel.hidden) return;
    mPanel.hidden = true; document.body.style.overflow = "";
  }
  if (mBtn) mBtn.addEventListener("click", openMobileSearch);
  if (mClose) mClose.addEventListener("click", closeMobileSearch);
  if (mPanel) mPanel.addEventListener("click", function (e) { if (e.target === mPanel) closeMobileSearch(); });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape") closeMobileSearch(); });
})();

/* ----- Search results page (/search/?q=) ----- */
(function () {
  var resultsEl = document.getElementById("searchResults");
  if (!resultsEl) return;
  var input = document.getElementById("searchPageInput"), sortSel = document.getElementById("searchSort"),
    countEl = document.getElementById("searchCount"), emptyEl = document.getElementById("searchEmpty");
  var q = (new URLSearchParams(location.search).get("q") || "").trim();
  if (input) input.value = q;
  var idx = afData("afSearchIndex") || [];
  if (!Array.isArray(idx)) idx = [];
  var currentItems = [];
  function fmt(n) { return window.AF_CART ? window.AF_CART.fmt(n) : afMoney(n); }
  function cardHtml(p) {
    var path = afSafeLocalPath(p.p), image = afSafeLocalPath(p.i);
    if (!path) return "";
    var from = p.ph > p.pr ? '<span class="from">From</span> ' : "";
    return '<article class="card"><a href="' + afRoot() + afEsc(path) + '/">' + (image ? '<img src="' + afRoot() + afEsc(image) + '" alt="' + afEsc(p.n) + '" width="600" height="450" loading="lazy" decoding="async">' : '') + '</a><h3><a href="' + afRoot() + afEsc(path) + '/">' + afEsc(p.n) + '</a></h3><p class="price">' + from + '<span class="aed">AED</span> ' + fmt(p.pr) + "</p></article>";
  }
  function render(items) {
    resultsEl.innerHTML = items.map(cardHtml).join("");
    if (countEl) countEl.textContent = items.length ? (items.length + " result" + (items.length === 1 ? "" : "s") + (q ? ' for "' + q + '"' : "")) : "";
    if (emptyEl) emptyEl.hidden = items.length > 0;
  }
  function applySort(items) {
    var mode = sortSel ? sortSel.value : "default";
    var arr = items.slice();
    if (mode === "price-asc") arr.sort(function (a, b) { return a.pr - b.pr; });
    else if (mode === "price-desc") arr.sort(function (a, b) { return b.pr - a.pr; });
    render(arr);
  }
  function localFilter(query) {
    var terms = query.toLowerCase().split(/\s+/).filter(Boolean);
    if (!terms.length) return idx.slice();
    return idx.filter(function (p) {
      var hay = (p.n + " " + p.p + " " + p.s).toLowerCase().replace(/-/g, " ");
      return terms.every(function (t) { return hay.indexOf(t) >= 0; });
    });
  }
  if (sortSel) sortSel.addEventListener("change", function () { applySort(currentItems); });
  if (!q) {
    currentItems = idx.slice(0, 24);
    render(currentItems);
    if (countEl) countEl.textContent = "Search the full Asghar Furniture catalog.";
    return;
  }
  currentItems = localFilter(q); applySort(currentItems);
  if (currentItems.length) return;
  afRequest("search/full?s=" + encodeURIComponent(q) + "&page=1&perPage=100", { cache: "no-store" })
    .then(afJsonResponse).then(function (res) {
      if (!res.ok || !Array.isArray(res.data.items)) return;
      var bySlug = {};
      idx.forEach(function (p) { bySlug[p.s] = p; });
      var items = res.data.items.map(function (it) { return bySlug[it.slug]; }).filter(Boolean);
      if (items.length) { currentItems = items; applySort(items); }
    }).catch(function () {});
})();

/* ----- Customization modal (official PDP pathway) ----- */
(function () {
  var modal = document.getElementById("custModal");
  if (!modal) return;
  var form = document.getElementById("custForm"), openBtn = document.getElementById("custOpen"),
    closeBtn = document.getElementById("custClose"), fileInput = document.getElementById("custFileInput"),
    fileBtn = document.getElementById("custFileBtn"), fileName = document.getElementById("custFileName"),
    errEl = document.getElementById("custError"), submitBtn = document.getElementById("custSubmit");
  var lastFocus = null, pending = false;
  function showError(text) { if (!errEl) return; errEl.textContent = text; errEl.hidden = !text; }
  function validateFile(file) {
    if (!file) return "";
    if (file.size > 5 * 1024 * 1024) return "Please choose an image smaller than 5 MB.";
    if (["image/jpeg", "image/png", "image/webp", "image/gif"].indexOf(file.type) < 0 || !/\.(jpe?g|png|webp|gif)$/i.test(file.name)) return "Please choose a JPG, PNG, WebP or GIF image.";
    return "";
  }
  function open() {
    lastFocus = document.activeElement;
    modal.hidden = false; document.body.style.overflow = "hidden";
    var f = form.querySelector("input[name=fullName]"); if (f) setTimeout(function () { f.focus(); }, 30);
  }
  function close() {
    modal.hidden = true; document.body.style.overflow = "";
    if (lastFocus && lastFocus.focus) lastFocus.focus();
  }
  if (openBtn) openBtn.addEventListener("click", open);
  if (closeBtn) closeBtn.addEventListener("click", close);
  modal.addEventListener("click", function (e) { if (e.target === modal) close(); });
  document.addEventListener("keydown", function (e) {
    if (modal.hidden) return;
    if (e.key === "Escape") { close(); return; }
    afTrapFocus(modal, e);
  });
  if (fileBtn && fileInput) fileBtn.addEventListener("click", function () { fileInput.click(); });
  if (fileInput) fileInput.addEventListener("change", function () {
    var file = fileInput.files && fileInput.files[0], error = validateFile(file);
    if (fileName) fileName.textContent = file ? file.name : "No file chosen";
    showError(error); if (error) fileInput.value = "";
  });
  if (form) form.addEventListener("submit", function (e) {
    e.preventDefault(); if (pending) return;
    showError("");
    var name = form.querySelector("[name=fullName]"), phone = form.querySelector("[name=phone]"), email = form.querySelector("[name=email]"), details = form.querySelector("[name=details]");
    if (!name.value.trim() || !details.value.trim()) { showError("Please enter your name and customization details."); (!name.value.trim() ? name : details).focus(); return; }
    if (!afValidEmail(email.value.trim())) { showError("Please enter a valid email address."); email.focus(); return; }
    if (!afValidPhone(phone.value.trim())) { showError("Please enter a valid phone number."); phone.focus(); return; }
    var file = fileInput && fileInput.files && fileInput.files[0], error = validateFile(file);
    if (error) { showError(error); return; }
    var trap = form.querySelector('[name="website"]'); if (trap && trap.value) { showError("Could not send your request. Please try again."); return; }
    var fd = new FormData(form);
    if (!fd.get("productName")) fd.append("productName", form.getAttribute("data-product-name") || "");
    var sku = form.getAttribute("data-product-sku"); if (sku && !fd.get("productSku")) fd.append("productSku", sku);
    pending = true; submitBtn.disabled = true; submitBtn.textContent = "SENDING...";
    afRequest("forms/customization", { method: "POST", body: fd })
      .then(afJsonResponse).then(function (res) {
        if (res.ok && res.data.ok !== false) { window.location.href = afRoot() + "customization/thank-you/"; return; }
        showError(res.data.message || "Could not send your request. Please try again.");
      }).catch(function () { showError("Network error. Your request was not sent. Please try again."); })
      .finally(function () { pending = false; submitBtn.disabled = false; submitBtn.textContent = "SEND"; });
  });
})();

/* ----- Checkout (official guest pathway) ----- */
(function () {
  var formWrap = document.getElementById("ckFormWrap");
  if (!formWrap || !window.AF_CART) return;
  var $ = function (id) { return document.getElementById(id); };
  var areas = afData("afCheckoutAreas") || [];
  if (!Array.isArray(areas)) areas = [];
  var coupon = null, couponPending = false, checkoutPending = false;
  function items() { return window.AF_CART.items(); }
  function attrsText(it) {
    var a = it.attrs || {}, parts = [];
    var size = a.size || a.Size, color = a.color || a.Color || a.colour || a.Colour;
    if (size) parts.push("Size: " + size);
    if (color) parts.push("Color: " + color);
    Object.keys(a).forEach(function (k) {
      var lk = k.toLowerCase();
      if (lk === "size" || lk === "color" || lk === "colour") return;
      if (a[k]) parts.push(k + ": " + a[k]);
    });
    return parts.length ? parts.join(" • ") : (it.option || "");
  }
  function deliveryCharge() {
    var city = $("ckCity").value, area = $("ckArea").value;
    for (var i = 0; i < areas.length; i++) if (areas[i].city === city && areas[i].area === area) return areas[i].charge || 0;
    return 0;
  }
  function totals() {
    var list = items();
    var sub = list.reduce(function (s, i) { return s + (i.price || 0) * (i.qty || 0); }, 0);
    var saleSub = list.reduce(function (s, i) {
      return (i.compareAtPrice != null && Number(i.compareAtPrice) > Number(i.price)) ? s + (i.price || 0) * (i.qty || 0) : s;
    }, 0);
    var pct = coupon ? (coupon.pct || 0) : 0;
    var base = sub;
    if (coupon && coupon.scope === "non_sale") base = sub - saleSub;
    else if (coupon && coupon.scope === "sale") base = saleSub;
    var disc = base * pct / 100;
    var del = deliveryCharge();
    return { sub: sub, pct: pct, disc: disc, del: del, total: Math.max(0, Math.round((sub - disc + del) * 100) / 100) };
  }
  function renderSummary() {
    var list = items(), t = totals();
    var mini = $("ckMiniItems");
    if (mini) {
      mini.innerHTML = list.map(function (it) {
        return '<div class="mini-item ck-mini-item">'
          + (it.image ? '<img class="mini-thumb" src="' + afRoot() + afEsc(it.image) + '" alt="" width="64" height="64">' : '<span class="mini-thumb"></span>')
          + '<div class="ck-mini-main"><div class="ck-mini-title">' + afEsc(it.title) + "</div>"
          + (attrsText(it) ? '<div class="ck-mini-meta">' + afEsc(attrsText(it)) + "</div>" : "")
          + '<div class="ck-mini-qty">Qty: ' + it.qty + "</div></div>"
          + '<div class="ck-mini-right">' + window.AF_CART.priceHtml((it.price || 0) * (it.qty || 0), it.currency) + "</div></div>";
      }).join("");
    }
    if ($("ckSubtotal")) $("ckSubtotal").textContent = afMoney(t.sub);
    if ($("ckDelivery")) $("ckDelivery").textContent = t.del === 0 ? "Free" : afMoney(t.del);
    var dRow = $("ckDiscountRow");
    if (dRow) {
      dRow.hidden = !(coupon && t.disc > 0);
      if ($("ckDiscountLabel")) $("ckDiscountLabel").textContent = "Discount (" + t.pct + "%)";
      if ($("ckDiscount")) $("ckDiscount").textContent = "-" + afMoney(t.disc);
    }
    if ($("ckTotal")) $("ckTotal").textContent = afMoney(t.total);
    var emptyCard = $("ckEmptyCard");
    if (emptyCard) emptyCard.hidden = list.length > 0;
    var success = $("ckSuccess");
    var showForm = list.length > 0 && !(success && !success.hidden);
    formWrap.style.display = showForm ? "" : "none";
  }
  function fillCities() {
    var sel = $("ckCity"), seen = {};
    areas.forEach(function (a) {
      if (!seen[a.city]) {
        seen[a.city] = 1;
        var o = document.createElement("option");
        o.value = a.city; o.textContent = a.city;
        sel.appendChild(o);
      }
    });
  }
  function fillAreas() {
    var city = $("ckCity").value, sel = $("ckArea");
    sel.innerHTML = "";
    if (!city) {
      sel.disabled = true;
      sel.innerHTML = '<option value="">Select city first</option>';
      renderSummary();
      return;
    }
    sel.disabled = false;
    var first = document.createElement("option");
    first.value = ""; first.textContent = "Select area";
    sel.appendChild(first);
    areas.filter(function (a) { return a.city === city; }).forEach(function (a) {
      var o = document.createElement("option");
      o.value = a.area; o.textContent = a.area;
      sel.appendChild(o);
    });
    renderSummary();
  }
  if ($("ckCity")) $("ckCity").addEventListener("change", fillAreas);
  if ($("ckArea")) $("ckArea").addEventListener("change", renderSummary);
  function showCouponMsg(text) {
    var m = $("ckCouponMsg");
    if (!m) return;
    m.textContent = text || "";
    m.hidden = !text;
  }
  function applyCouponState() {
    var applied = $("ckCouponApplied");
    if (applied) applied.hidden = !coupon;
    if (coupon && $("ckCouponCode")) $("ckCouponCode").textContent = coupon.code;
    renderSummary();
  }
  var applyBtn = $("ckCouponApply");
  if (applyBtn) applyBtn.addEventListener("click", function () {
    if (couponPending) return;
    var code = ($("ckCoupon").value || "").trim().toUpperCase();
    showCouponMsg("");
    if (code === "FAZAA20") { coupon = null; applyCouponState(); showCouponMsg("Please verify Fazaa first to use FAZAA20."); return; }
    if (!code) { coupon = null; applyCouponState(); return; }
    var email = ($("ckEmail").value || "").trim();
    if (["ADCB5", "ADCB10", "AHB5", "AHB10"].indexOf(code) < 0 && !email) {
      showCouponMsg("Please enter your email first, then apply the coupon."); return;
    }
    if (email && !afValidEmail(email)) { showCouponMsg("Please enter a valid email address."); return; }
    couponPending = true; applyBtn.disabled = true;
    afRequest("coupons/validate", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ code: code, email: email, items: items().map(function (i) { return { price: i.price, qty: i.qty, compareAtPrice: i.compareAtPrice != null ? i.compareAtPrice : null }; }) })
    }).then(afJsonResponse).then(function (res) {
      var data = res.data, value = data.coupon;
      if (!res.ok || !data.ok || !value || !isFinite(Number(value.pct)) || Number(value.pct) < 0 || Number(value.pct) > 100) {
        coupon = null; applyCouponState(); showCouponMsg(data.message || "This coupon code is not valid."); return;
      }
      coupon = { code: String(value.code || code).slice(0, 40), pct: Number(value.pct), scope: ["sale", "non_sale"].indexOf(value.scope) >= 0 ? value.scope : "all" };
      applyCouponState();
    }).catch(function () { coupon = null; applyCouponState(); showCouponMsg("Could not validate coupon. Please try again."); })
      .finally(function () { couponPending = false; applyBtn.disabled = false; });
  });
  var removeBtn = $("ckCouponRemove");
  if (removeBtn) removeBtn.addEventListener("click", function () {
    if (couponPending) return;
    coupon = null;
    $("ckCoupon").value = "";
    showCouponMsg("");
    applyCouponState();
  });
  var emailInput = $("ckEmail");
  if (emailInput) emailInput.addEventListener("input", function () {
    if (coupon && ["FAZAA20", "ADCB5", "ADCB10", "AHB5", "AHB10"].indexOf(String(coupon.code || "").toUpperCase()) < 0) {
      coupon = null; applyCouponState();
      showCouponMsg("Email changed. Please apply the coupon again.");
    }
  });
  function setErr(id, text) {
    var el = $(id);
    if (!el) return;
    el.textContent = text || ""; el.hidden = !text;
    var field = document.querySelector('[aria-describedby="' + id + '"]');
    if (field) { if (text) field.setAttribute("aria-invalid", "true"); else field.removeAttribute("aria-invalid"); }
  }
  function validate() {
    var errs = {};
    var email = $("ckEmail").value.trim();
    if (email) { if (!afValidEmail(email)) errs.email = "Please enter a valid email address."; }
    else errs.email = "Email is required.";
    if (!$("ckFirst").value.trim()) errs.first = "First name is required.";
    var phone = $("ckPhone").value.trim();
    if (phone) { if (!afValidPhone(phone)) errs.phone = "Please enter a valid phone number."; }
    else errs.phone = "Phone number is required.";
    if (!$("ckCity").value) errs.city = "Please select a city / emirate.";
    if (!$("ckArea").value) errs.area = "Please select an area.";
    if (!$("ckAddress1").value.trim()) errs.address1 = "Address line 1 is required.";
    if (!$("ckAgree").checked) errs.agree = "You must accept the terms to continue.";
    setErr("errEmail", errs.email); setErr("errFirst", errs.first); setErr("errPhone", errs.phone);
    setErr("errCity", errs.city); setErr("errArea", errs.area); setErr("errAddress1", errs.address1);
    setErr("errAgree", errs.agree);
    return errs;
  }
  function paymentMessage(text) {
    var el = $("ckPayErr"); if (!el) return; el.textContent = text || ""; el.hidden = !text;
  }
  function selectedPayment() {
    var r = document.querySelector('input[name="pay"]:checked');
    return r ? r.value : "tabby";
  }
  function waFallbackLink(contact, list, t, payment) {
    var lines = list.map(function (it) {
      return "• " + it.title + (attrsText(it) ? " (" + attrsText(it) + ")" : "") + " × " + it.qty + " — AED " + afMoney((it.price || 0) * (it.qty || 0));
    });
    var msg = "Hi Asghar Furniture, I would like to place an order:\n" + lines.join("\n")
      + "\nTotal: AED " + afMoney(t.total)
      + "\nName: " + contact.first + " " + contact.last
      + "\nPhone: +971 " + contact.phone
      + "\nEmail: " + contact.email
      + "\nAddress: " + contact.address1 + (contact.address2 ? ", " + contact.address2 : "") + ", " + contact.area + ", " + contact.city
      + "\nPayment: " + payment;
    return "https://wa.me/971800274427?text=" + encodeURIComponent(msg);
  }
  var placeBtn = $("ckPlaceOrder");
  function fallback(contact, list, total, payment) {
    var fb = $("ckWaFallback"), send = $("ckWaSend");
    if (afIsSandbox() || !fb || !send) return;
    send.href = waFallbackLink(contact, list, total, payment); fb.hidden = false;
  }
  if (placeBtn) formWrap.addEventListener("submit", function (e) {
    e.preventDefault(); if (checkoutPending) return;
    if (couponPending) { paymentMessage("Please wait for the coupon check to finish."); return; }
    var list = items();
    if (!list.length) { paymentMessage("Your cart is empty."); return; }
    var errs = validate();
    if (Object.keys(errs).length) { var first = formWrap.querySelector('[aria-invalid="true"]'); if (first) first.focus(); return; }
    var payment = selectedPayment();
    if (payment === "applepay" && !(window.ApplePaySession && window.ApplePaySession.canMakePayments && window.ApplePaySession.canMakePayments())) {
      paymentMessage("Apple Pay is not available on this device/browser."); return;
    }
    var contact = {
      email: $("ckEmail").value.trim(), first: $("ckFirst").value.trim(), last: $("ckLast").value.trim(),
      phone: $("ckPhone").value.trim(), city: $("ckCity").value, area: $("ckArea").value,
      address1: $("ckAddress1").value.trim(), address2: $("ckAddress2").value.trim()
    };
    var t = totals(), fb = $("ckWaFallback");
    if (fb) fb.hidden = true;
    paymentMessage(""); checkoutPending = true; placeBtn.disabled = true; placeBtn.setAttribute("aria-busy", "true");
    afRequest("checkout", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ contact: contact, items: list, coupon: coupon, payment: payment, fazaa: null, loyalty: null,
        totals: { subtotal: t.sub, discountPct: t.pct, discount: t.disc, delivery: t.del, total: t.total, loyalty_discount_aed: 0, currency: "AED" } })
    }).then(afJsonResponse).then(function (res) {
      var j = res.data;
      if (!res.ok || !j.ok) { paymentMessage(j.error || j.message || "Failed to create order. Please choose another payment method."); fallback(contact, list, t, payment); return; }
      if (j.paymentProvider && j.paymentProvider !== payment) { paymentMessage("The payment provider returned an unexpected response. Your cart has not been cleared."); return; }
      if (["tabby", "tamara", "paypal"].indexOf(j.paymentProvider) >= 0) {
        if (!j.redirectUrl || !afTrustedPaymentUrl(j.paymentProvider, j.redirectUrl)) { paymentMessage("The payment provider returned an invalid link. Your cart has not been cleared."); return; }
        window.location.href = j.redirectUrl; return;
      }
      if (j.paymentProvider === "ccavenue" && j.ccavenue) {
        var wrap = $("ckCcavWrap"), frame = $("ckCcavFrame");
        if (!j.ccavenue.url || !afTrustedPaymentUrl("ccavenue", j.ccavenue.url) || !j.ccavenue.encRequest || !j.ccavenue.accessCode) { paymentMessage("The payment provider returned an invalid link. Your cart has not been cleared."); return; }
        if (wrap && frame) {
          var url = new URL(j.ccavenue.url, window.location.href); url.searchParams.set("command", "initiateTransaction"); url.searchParams.set("encRequest", j.ccavenue.encRequest); url.searchParams.set("access_code", j.ccavenue.accessCode);
          frame.src = url.href; wrap.hidden = false; wrap.scrollIntoView({ behavior: "smooth" });
        }
        return;
      }
      if (j.paid !== true && j.status !== "paid" && j.status !== "completed") { paymentMessage("Payment confirmation is unavailable. Your cart has not been cleared; please contact us before trying again."); return; }
      window.AF_CART.clear(); coupon = null; applyCouponState();
      var success = $("ckSuccess"); if (success) success.hidden = false;
      renderSummary(); if (window.AF_CART.refresh) window.AF_CART.refresh();
    }).catch(function () { paymentMessage("Could not contact server. Please try again."); fallback(contact, list, t, payment); })
      .finally(function () { checkoutPending = false; placeBtn.disabled = false; placeBtn.removeAttribute("aria-busy"); });
  });
  // Apple Pay row only where the device supports it (official behaviour)
  if (window.ApplePaySession && window.ApplePaySession.canMakePayments && window.ApplePaySession.canMakePayments()) {
    var ar = $("ckAppleRow"); if (ar) ar.hidden = false;
  }
  fillCities();
  renderSummary();
  if (window.AF_CART.refresh) window.AF_CART.refresh();
})();

