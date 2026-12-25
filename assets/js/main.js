/* Asghar Furniture — lightweight storefront behavior (no dependencies) */
(function () {
  "use strict";

  /* ---------- Footer year ---------- */
  var yearEl = document.getElementById("year");
  if (yearEl) yearEl.textContent = new Date().getFullYear();

  /* ---------- Mobile menu toggle ---------- */
  var menuBtn = document.getElementById("menuBtn");
  var mainNav = document.getElementById("mainNav");
  if (menuBtn && mainNav) {
    menuBtn.addEventListener("click", function () {
      var open = mainNav.classList.toggle("open");
      menuBtn.setAttribute("aria-expanded", open ? "true" : "false");
      menuBtn.setAttribute("aria-label", open ? "Close menu" : "Open menu");
    });
    /* Close the menu after tapping a link (mobile) */
    mainNav.addEventListener("click", function (e) {
      if (e.target.closest("a")) {
        mainNav.classList.remove("open");
        menuBtn.setAttribute("aria-expanded", "false");
      }
    });
  }

  /* ---------- Sticky header shadow + back-to-top button ---------- */
  var header = document.getElementById("siteHeader");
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
    track.innerHTML += track.innerHTML; /* duplicate content; CSS animates -50% */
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
      if (countEl) {
        countEl.textContent = (visible.length === cards.length)
          ? cards.length + " products"
          : "Showing " + visible.length + " of " + cards.length + " products";
      }
    }
    chips.forEach(function (chip) {
      chip.addEventListener("click", function () {
        chips.forEach(function (c) { c.classList.remove("active"); });
        chip.classList.add("active");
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
    chips.forEach(function (c) { c.classList.toggle("active", c.getAttribute("data-sub") === state.sub); });
    if (sortSel && state.sort) sortSel.value = state.sort;
    if (savedState.sub || savedState.sort || savedState.q) apply();
  });

  /* Enquiry/contact form: static-site placeholder submit */
  document.querySelectorAll(".enquiry-form").forEach(function (form) {
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var ok = document.getElementById("formSuccess");
      if (ok) ok.classList.add("show");
      form.reset();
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
    if (!it) return null;
    if (it.title || it.productId) {
      it.productId = String(it.productId || it.slug || "");
      it.title = it.title || it.name || "";
      it.attrs = it.attrs || {};
      it.currency = it.currency || "AED";
      it.qty = Math.max(1, Math.floor(it.qty || 1));
      it.price = parseFloat(it.price) || 0;
      if (!it.key) it.key = cartKeyFor(it);
      return it;
    }
    var out = {
      productId: String(it.slug || ""), slug: it.slug || "", title: it.name || "",
      sku: "", price: parseFloat(it.price) || 0, compareAtPrice: null,
      qty: Math.max(1, Math.floor(it.qty || 1)), image: it.image || "",
      currency: "AED", variantId: null, href: "", attrs: {}, option: it.option || ""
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
    item.key = cartKeyFor(item);
    var found = null;
    for (var i = 0; i < items.length; i++) if (items[i].key === item.key) { found = items[i]; break; }
    if (found) found.qty += item.qty > 0 ? item.qty : 1;
    else items.push(item);
    saveCartItems(items);
    return item.key;
  }
  function updateCartQty(key, qty) {
    var items = loadCartItems();
    for (var i = 0; i < items.length; i++) if (items[i].key === key) items[i].qty = Math.max(1, Math.floor(qty || 1));
    saveCartItems(items);
  }
  function removeCartItem(key) { saveCartItems(loadCartItems().filter(function (i) { return i.key !== key; })); }
  function clearCart() { saveCartItems([]); }
  function updateBadge() {
    var b = document.getElementById("cartCount"); if (!b) return;
    var n = cartCountItems();
    b.textContent = n; b.hidden = n === 0;
    b.setAttribute("aria-label", n + " items in cart");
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
  var latestKey = null;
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
        + '<button type="button" class="mini-qty-btn" data-mini-dec aria-label="Decrease quantity">–</button>'
        + '<input class="mini-qty-input" value="' + it.qty + '" readonly aria-label="Quantity">'
        + '<button type="button" class="mini-qty-btn" data-mini-inc aria-label="Increase quantity">+</button></div>'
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
    renderMiniCart();
    miniDrawer.classList.add("open"); miniDrawer.setAttribute("aria-hidden", "false");
    if (miniOverlay) { miniOverlay.hidden = false; requestAnimationFrame(function () { miniOverlay.classList.add("show"); }); }
    document.body.style.overflow = "hidden";
    var c = document.getElementById("miniClose"); if (c) setTimeout(function () { c.focus(); }, 0);
  }
  function closeMiniCart() {
    if (!miniDrawer) return;
    miniDrawer.classList.remove("open"); miniDrawer.setAttribute("aria-hidden", "true");
    if (miniOverlay) { miniOverlay.classList.remove("show"); miniOverlay.hidden = true; }
    document.body.style.overflow = "";
  }
  if (miniDrawer) {
    var mc = document.getElementById("miniClose"); if (mc) mc.addEventListener("click", closeMiniCart);
    if (miniOverlay) miniOverlay.addEventListener("click", closeMiniCart);
    document.addEventListener("keydown", function (e) { if (e.key === "Escape" && miniDrawer.classList.contains("open")) closeMiniCart(); });
    var mco = document.getElementById("miniCheckout"); if (mco) mco.addEventListener("click", function () { window.location.href = rootPrefix() + "checkout/"; });
    var mvc = document.getElementById("miniViewCart"); if (mvc) mvc.addEventListener("click", function () { window.location.href = rootPrefix() + "cart/"; });
    miniDrawer.addEventListener("click", function (e) {
      var row = closestEl(e.target, ".mini-row"); if (!row) return;
      var key = row.getAttribute("data-key");
      var items = loadCartItems(), cur = null;
      items.forEach(function (i) { if (i.key === key) cur = i; });
      if (e.target.closest("[data-mini-inc]")) { if (cur) updateCartQty(key, cur.qty + 1); }
      else if (e.target.closest("[data-mini-dec]")) { if (cur) updateCartQty(key, cur.qty - 1); }
      else if (e.target.closest("[data-mini-remove]")) { removeCartItem(key); }
      else return;
      renderMiniCart(); renderCartPage();
    });
    renderMiniCart();
  }
  /* ----- Add to cart / Buy now (official PDP pathway) ----- */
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
        + '<div class="cart-qtywrap"><button type="button" class="cart-qty-btn" data-cart-dec aria-label="Decrease quantity">–</button><input class="cart-qty-input" value="' + it.qty + '" readonly><button type="button" class="cart-qty-btn" data-cart-inc aria-label="Increase quantity">+</button></div>'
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
      });
    }
    slides.forEach(function (s) { var im = new Image(); im.src = s; });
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
    function loadR() { try { return JSON.parse(localStorage.getItem(RKEY)) || []; } catch (e) { return []; } }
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

/* Homepage hero slider (official 3-second rotation) */
(function () {
  var slider = document.querySelector(".home-slider");
  if (!slider) return;
  var slides = Array.prototype.slice.call(slider.querySelectorAll(".hs-slide"));
  var dots = Array.prototype.slice.call(slider.querySelectorAll(".hs-dot"));
  if (slides.length < 2) return;
  var cur = 0, timer = null;
  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  function show(i) {
    cur = ((i % slides.length) + slides.length) % slides.length;
    slides.forEach(function (s, j) { s.classList.toggle("is-active", j === cur); });
    dots.forEach(function (d, j) { d.classList.toggle("is-active", j === cur); });
  }
  function play() { if (reduce || timer) return; timer = setInterval(function () { show(cur + 1); }, 3000); }
  function stop() { if (timer) { clearInterval(timer); timer = null; } }
  dots.forEach(function (d, j) { d.addEventListener("click", function () { show(j); stop(); play(); }); });
  slider.addEventListener("mouseenter", stop);
  slider.addEventListener("mouseleave", play);
  slider.addEventListener("focusin", stop);
  slider.addEventListener("focusout", play);
  show(0); play();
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
    if (window.history.length > 1) window.history.back();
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
function afMoney(n) {
  return Number(n || 0).toLocaleString("en-AE", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}
function afRoot() {
  return (document.body && document.body.getAttribute("data-root-prefix")) || "../";
}

/* ----- Newsletter signup (official footer pathway) ----- */
(function () {
  document.querySelectorAll(".nl-form").forEach(function (form) {
    var emailEl = form.querySelector(".nl-email"), agreeEl = form.querySelector(".nl-agree"),
      btn = form.querySelector(".nl-btn"), msg = form.querySelector(".af-nl-msg");
    function showMsg(text, ok) {
      if (!msg) return;
      msg.textContent = text; msg.hidden = false; msg.classList.toggle("ok", !!ok);
    }
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      if (!agreeEl.checked) { showMsg("Please agree to the terms to subscribe.", false); return; }
      var email = emailEl.value.trim();
      if (!email) return;
      btn.disabled = true;
      var old = btn.textContent; btn.textContent = "PLEASE WAIT...";
      fetch("https://react.asgharfurniture.ae/api/newsletter/subscribe", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: email })
      }).then(function (r) {
        return r.json().catch(function () { return null; }).then(function (j) { return { ok: r.ok, j: j }; });
      }).then(function (res) {
        if (res.ok) { showMsg((res.j && res.j.message) || "Subscribed!", true); emailEl.value = ""; agreeEl.checked = false; }
        else showMsg((res.j && res.j.message) || "Something went wrong. Please try again.", false);
      }).catch(function () { showMsg("Network error. Please try again.", false); })
        .finally(function () { btn.disabled = false; btn.textContent = old; });
    });
  });
})();

/* ----- Header search: live suggestions + submit to /search/?q= (official pathway) ----- */
(function () {
  var API = "https://react.asgharfurniture.ae/api/search/full";
  var slugMapCache = null;
  function slugMap() {
    if (window.AF_SEARCH_INDEX) {
      var m = {};
      window.AF_SEARCH_INDEX.forEach(function (p) { m[p.s] = p; });
      return Promise.resolve(m);
    }
    if (!slugMapCache) {
      slugMapCache = fetch(afRoot() + "data/products.json").then(function (r) { return r.json(); })
        .then(function (arr) {
          var m = {};
          arr.forEach(function (p) { m[p.slug] = { s: p.slug, p: p.path, i: p.image, n: p.name, pr: parseFloat(p.price) || 0, ph: parseFloat(p.price_high) || 0 }; });
          return m;
        }).catch(function () { return {}; });
    }
    return slugMapCache;
  }
  function localSuggest(q) {
    return slugMap().then(function (m) {
      var ql = q.toLowerCase(), out = [];
      Object.keys(m).forEach(function (k) {
        var p = m[k];
        if (out.length < 6 && ((p.n || "").toLowerCase().indexOf(ql) >= 0 || (p.p || "").toLowerCase().indexOf(ql) >= 0)) {
          out.push({ name: p.n, path: p.p, image: p.i, price: p.pr });
        }
      });
      return out;
    });
  }
  function remoteSuggest(q) {
    return fetch(API + "?s=" + encodeURIComponent(q) + "&page=1&perPage=6", { cache: "no-store" })
      .then(function (r) { if (!r.ok) throw new Error("bad"); return r.json(); })
      .then(function (j) {
        var items = (j.items || []).map(function (it) {
          var cats = Array.isArray(it.categoryPathSlugs) ? it.categoryPathSlugs.join("/") : "";
          return { name: it.title, slug: it.slug, path: cats ? cats + "/" + it.slug : it.slug, image: "", price: it.price };
        });
        return slugMap().then(function (m) {
          items.forEach(function (it) {
            var hit = m[it.slug];
            if (hit) { it.path = hit.p; it.image = hit.i; }
          });
          return items;
        });
      });
  }
  function renderSuggest(box, items) {
    if (!box) return;
    if (!items.length) { box.hidden = true; box.innerHTML = ""; return; }
    box.innerHTML = items.map(function (it) {
      return '<a class="hdr-suggest-item" href="' + afRoot() + afEsc(it.path) + '/">'
        + (it.image ? '<img src="' + afRoot() + afEsc(it.image) + '" alt="" width="44" height="44" loading="lazy">' : "")
        + '<span class="hdr-suggest-main"><span class="hdr-suggest-name">' + afEsc(it.name) + '</span>'
        + '<span class="hdr-suggest-price">AED ' + afMoney(it.price) + "</span></span></a>";
    }).join("");
    box.hidden = false;
  }
  function bindSearch(input, box) {
    if (!input) return;
    var t = null;
    input.addEventListener("input", function () {
      var q = input.value.trim();
      clearTimeout(t);
      if (q.length < 2) { if (box) box.hidden = true; return; }
      t = setTimeout(function () {
        remoteSuggest(q).then(function (items) { renderSuggest(box, items); })
          .catch(function () { return localSuggest(q).then(function (items) { renderSuggest(box, items); }); });
      }, 250);
    });
    input.addEventListener("keydown", function (e) { if (e.key === "Escape" && box) box.hidden = true; });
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
  var idx = window.AF_SEARCH_INDEX || [];
  var currentItems = [];
  function fmt(n) { return window.AF_CART ? window.AF_CART.fmt(n) : afMoney(n); }
  function cardHtml(p) {
    var from = p.ph > p.pr ? '<span class="from">From</span> ' : "";
    return '<article class="card"><a href="' + afRoot() + afEsc(p.p) + '/"><img src="' + afRoot() + afEsc(p.i) + '" alt="' + afEsc(p.n) + '" width="600" height="450" loading="lazy" decoding="async"></a><h3><a href="' + afRoot() + afEsc(p.p) + '/">' + afEsc(p.n) + '</a></h3><p class="price">' + from + '<span class="aed">AED</span> ' + fmt(p.pr) + "</p></article>";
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
  fetch("https://react.asgharfurniture.ae/api/search/full?s=" + encodeURIComponent(q) + "&page=1&perPage=100", { cache: "no-store" })
    .then(function (r) { if (!r.ok) throw new Error("bad"); return r.json(); })
    .then(function (j) {
      var bySlug = {};
      idx.forEach(function (p) { bySlug[p.s] = p; });
      var items = (j.items || []).map(function (it) { return bySlug[it.slug]; }).filter(Boolean);
      if (!items.length && j.total > 0) throw new Error("unmapped");
      currentItems = items;
      applySort(items);
    })
    .catch(function () { currentItems = localFilter(q); applySort(currentItems); });
})();

/* ----- Customization modal (official PDP pathway) ----- */
(function () {
  var modal = document.getElementById("custModal");
  if (!modal) return;
  var form = document.getElementById("custForm"), openBtn = document.getElementById("custOpen"),
    closeBtn = document.getElementById("custClose"), fileInput = document.getElementById("custFileInput"),
    fileBtn = document.getElementById("custFileBtn"), fileName = document.getElementById("custFileName"),
    errEl = document.getElementById("custError"), submitBtn = document.getElementById("custSubmit");
  var lastFocus = null;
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
  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && !modal.hidden) close(); });
  if (fileBtn && fileInput) fileBtn.addEventListener("click", function () { fileInput.click(); });
  if (fileInput) fileInput.addEventListener("change", function () {
    if (fileName) fileName.textContent = (fileInput.files && fileInput.files[0]) ? fileInput.files[0].name : "No file chosen";
  });
  if (form) form.addEventListener("submit", function (e) {
    e.preventDefault();
    errEl.hidden = true;
    var fd = new FormData();
    fd.append("fullName", form.querySelector("[name=fullName]").value);
    fd.append("phone", form.querySelector("[name=phone]").value);
    fd.append("email", form.querySelector("[name=email]").value);
    fd.append("details", form.querySelector("[name=details]").value);
    fd.append("productName", form.getAttribute("data-product-name") || "");
    var sku = form.getAttribute("data-product-sku");
    if (sku) fd.append("productSku", sku);
    if (fileInput && fileInput.files && fileInput.files[0]) fd.append("file", fileInput.files[0]);
    submitBtn.disabled = true; submitBtn.textContent = "SENDING...";
    fetch("https://react.asgharfurniture.ae/api/forms/customization", { method: "POST", body: fd })
      .then(function (r) {
        if (!r.ok) throw new Error("bad");
        window.location.href = afRoot() + "customization/thank-you/";
      })
      .catch(function () {
        errEl.textContent = "Something went wrong. Please try again.";
        errEl.hidden = false;
        submitBtn.disabled = false; submitBtn.textContent = "SEND";
      });
  });
})();

/* ----- Checkout (official guest pathway) ----- */
(function () {
  var formWrap = document.getElementById("ckFormWrap");
  if (!formWrap || !window.AF_CART) return;
  var $ = function (id) { return document.getElementById(id); };
  var areas = window.AF_CHECKOUT_AREAS || [];
  var coupon = null;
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
    return { sub: sub, pct: pct, disc: disc, del: del, total: Math.max(0, Math.round(sub - disc + del)) };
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
    var code = ($("ckCoupon").value || "").trim().toUpperCase();
    showCouponMsg("");
    if (code === "FAZAA20") { coupon = null; applyCouponState(); showCouponMsg("Please verify Fazaa first to use FAZAA20."); return; }
    if (!code) { coupon = null; applyCouponState(); return; }
    var email = ($("ckEmail").value || "").trim();
    if (["ADCB5", "ADCB10", "AHB5", "AHB10"].indexOf(code) < 0 && !email) {
      showCouponMsg("Please enter your email first, then apply the coupon.");
      return;
    }
    fetch("https://react.asgharfurniture.ae/api/coupons/validate", {
      method: "POST", headers: { "Content-Type": "application/json" }, credentials: "include",
      body: JSON.stringify({
        code: code, email: email,
        items: items().map(function (i) { return { price: i.price, qty: i.qty, compareAtPrice: i.compareAtPrice != null ? i.compareAtPrice : null }; })
      })
    }).then(function (r) {
      return r.json().catch(function () { return null; }).then(function (j) { return { ok: r.ok, j: j }; });
    }).then(function (res) {
      if (!res.ok || !res.j || !res.j.ok) {
        coupon = null; applyCouponState();
        showCouponMsg((res.j && res.j.message) || "This coupon code is not valid.");
        return;
      }
      coupon = res.j.coupon;
      applyCouponState();
    }).catch(function () {
      coupon = null; applyCouponState();
      showCouponMsg("Could not validate coupon. Please try again.");
    });
  });
  var removeBtn = $("ckCouponRemove");
  if (removeBtn) removeBtn.addEventListener("click", function () {
    coupon = null;
    $("ckCoupon").value = "";
    showCouponMsg("");
    applyCouponState();
  });
  var emailInput = $("ckEmail");
  if (emailInput) emailInput.addEventListener("input", function () {
    if (coupon && ["FAZAA20", "ADCB5", "ADCB10"].indexOf(String(coupon.code || "").toUpperCase()) < 0) {
      coupon = null; applyCouponState();
      showCouponMsg("Email changed. Please apply the coupon again.");
    }
  });
  function setErr(id, text) {
    var el = $(id);
    if (!el) return;
    el.textContent = text || "";
    el.hidden = !text;
  }
  function validate() {
    var errs = {};
    var email = $("ckEmail").value.trim();
    if (email) { if (!/\S+@\S+\.\S+/.test(email)) errs.email = "Please enter a valid email address."; }
    else errs.email = "Email is required.";
    if (!$("ckFirst").value.trim()) errs.first = "First name is required.";
    var phone = $("ckPhone").value.trim();
    if (phone) { if (phone.replace(/\D/g, "").length < 9) errs.phone = "Please enter a valid phone number."; }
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
  if (placeBtn) placeBtn.addEventListener("click", function () {
    var list = items();
    if (!list.length) { alert("Your cart is empty."); return; }
    var errs = validate();
    if (Object.keys(errs).length) return;
    var payment = selectedPayment();
    if (payment === "applepay" && !(window.ApplePaySession && window.ApplePaySession.canMakePayments && window.ApplePaySession.canMakePayments())) {
      alert("Apple Pay is not available on this device/browser.");
      return;
    }
    var contact = {
      email: $("ckEmail").value.trim(), first: $("ckFirst").value.trim(), last: $("ckLast").value.trim(),
      phone: $("ckPhone").value.trim(), city: $("ckCity").value, area: $("ckArea").value,
      address1: $("ckAddress1").value.trim(), address2: $("ckAddress2").value.trim()
    };
    var t = totals();
    var payErr = $("ckPayErr");
    if (payErr) payErr.hidden = true;
    placeBtn.disabled = true;
    fetch("https://react.asgharfurniture.ae/api/checkout", {
      method: "POST", headers: { "Content-Type": "application/json" }, credentials: "include",
      body: JSON.stringify({
        contact: contact, items: list, coupon: coupon, payment: payment, fazaa: null,
        loyalty: null,
        totals: { subtotal: t.sub, discountPct: t.pct, discount: t.disc, delivery: t.del, total: t.total, loyalty_discount_aed: 0, currency: "AED" }
      })
    }).then(function (r) {
      return r.json().catch(function () { return null; }).then(function (j) { return { ok: r.ok, j: j || {} }; });
    }).then(function (res) {
      placeBtn.disabled = false;
      var j = res.j;
      if (!res.ok || !j.ok) {
        var msg = j.error || j.message || "Failed to create order. Please choose another payment method.";
        alert(msg);
        var fb = $("ckWaFallback"), send = $("ckWaSend");
        if (fb && send) { send.href = waFallbackLink(contact, list, t, payment); fb.hidden = false; }
        return;
      }
      if ((j.paymentProvider === "tabby" || j.paymentProvider === "tamara") && j.redirectUrl) {
        window.location.href = j.redirectUrl; return;
      }
      if (j.paymentProvider === "ccavenue" && j.ccavenue) {
        var wrap = $("ckCcavWrap"), frame = $("ckCcavFrame");
        if (wrap && frame) {
          frame.src = j.ccavenue.url + "?command=initiateTransaction&encRequest=" + encodeURIComponent(j.ccavenue.encRequest) + "&access_code=" + encodeURIComponent(j.ccavenue.accessCode);
          wrap.hidden = false;
          wrap.scrollIntoView({ behavior: "smooth" });
        }
        return;
      }
      window.AF_CART.clear();
      coupon = null; applyCouponState();
      var success = $("ckSuccess");
      if (success) success.hidden = false;
      renderSummary();
      if (window.AF_CART.refresh) window.AF_CART.refresh();
    }).catch(function () {
      placeBtn.disabled = false;
      alert("Could not contact server. Please try again.");
      var fb2 = $("ckWaFallback"), send2 = $("ckWaSend");
      if (fb2 && send2) { send2.href = waFallbackLink(contact, list, t, payment); fb2.hidden = false; }
    });
  });
  // Apple Pay row only where the device supports it (official behaviour)
  if (window.ApplePaySession && window.ApplePaySession.canMakePayments && window.ApplePaySession.canMakePayments()) {
    var ar = $("ckAppleRow"); if (ar) ar.hidden = false;
  }
  fillCities();
  renderSummary();
  if (window.AF_CART.refresh) window.AF_CART.refresh();
})();

