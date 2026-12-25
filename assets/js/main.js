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

  /* ----- Cart (localStorage) ----- */
  var CART_KEY = "af_cart_v1";
  function loadCart() { try { return JSON.parse(localStorage.getItem(CART_KEY)) || []; } catch (e) { return []; } }
  function saveCart(c) { try { localStorage.setItem(CART_KEY, JSON.stringify(c)); } catch (e) {} }
  function updateBadge() {
    var b = document.getElementById("cartCount"); if (!b) return;
    var n = loadCart().reduce(function (s, i) { return s + (+i.qty || 0); }, 0);
    b.textContent = n; b.hidden = n === 0;
  }
  function addToCart(item) {
    var cart = loadCart(), found = null;
    for (var i = 0; i < cart.length; i++) {
      if (cart[i].slug === item.slug && cart[i].option === item.option) { found = cart[i]; break; }
    }
    if (found) found.qty = Math.min(99, found.qty + item.qty); else cart.push(item);
    saveCart(cart); updateBadge();
  }
  document.addEventListener("click", function (e) {
    var btn = closestEl(e.target, "[data-add-to-cart]"); if (!btn) return;
    e.preventDefault();
    var scope = closestEl(btn, ".pd-page") || document;
    var qtyEl = scope.querySelector("#pdQty");
    var optParts = [];
    scope.querySelectorAll("select[data-opt]").forEach(function (s) { if (s.value) optParts.push(s.value); });
    var qty = qtyEl ? Math.max(1, Math.min(10, parseInt(qtyEl.value || "1", 10) || 1)) : 1;
    addToCart({
      slug: btn.getAttribute("data-slug"), name: btn.getAttribute("data-name"),
      price: parseFloat(btn.getAttribute("data-price")) || 0,
      image: btn.getAttribute("data-image"), qty: qty,
      option: optParts.join("; ")
    });
    var old = btn.textContent;
    btn.textContent = "Added to Cart ✓"; btn.classList.add("added");
    setTimeout(function () { btn.textContent = old; btn.classList.remove("added"); }, 1600);
  });
  updateBadge();

  /* ----- Cart page ----- */
  function renderCart() {
    var wrap = document.getElementById("cartItems"); if (!wrap) return;
    var cart = loadCart();
    var empty = document.getElementById("cartEmpty"), summary = document.getElementById("cartSummary");
    if (!cart.length) { wrap.innerHTML = ""; if (empty) empty.hidden = false; if (summary) summary.hidden = true; return; }
    if (empty) empty.hidden = true; if (summary) summary.hidden = false;
    var html = "", total = 0;
    cart.forEach(function (it, idx) {
      total += it.price * it.qty;
      html += '<div class="cart-row" data-idx="' + idx + '">'
        + '<img src="../' + escHtml(it.image) + '" alt="" width="72" height="72">'
        + '<div class="cart-row-info"><strong>' + escHtml(it.name) + '</strong>'
        + (it.option ? '<span>' + escHtml(it.option) + '</span>' : '')
        + '<span class="cart-row-price">AED ' + fmtMoney(it.price) + "</span></div>"
        + '<div class="cart-qty"><button type="button" data-cartdec aria-label="Decrease quantity">−</button><span>' + it.qty + '</span><button type="button" data-cartinc aria-label="Increase quantity">+</button></div>'
        + '<div class="cart-row-total">AED ' + fmtMoney(it.price * it.qty) + '</div>'
        + '<button type="button" class="cart-remove" data-cartremove>Remove</button></div>';
    });
    wrap.innerHTML = html;
    var sub = document.getElementById("cartSubtotal");
    if (sub) sub.textContent = "AED " + fmtMoney(total);
    var wa = document.getElementById("cartWhatsApp");
    if (wa) {
      var lines = cart.map(function (it) {
        return "• " + it.name + (it.option ? " (" + it.option + ")" : "") + " × " + it.qty + " — AED " + fmtMoney(it.price * it.qty);
      });
      wa.href = "https://wa.me/971800274427?text=" + encodeURIComponent("Hi Asghar Furniture, I would like to order:\n" + lines.join("\n") + "\nTotal: AED " + fmtMoney(total));
    }
  }
  if (document.getElementById("cartItems")) renderCart();
  document.addEventListener("click", function (e) {
    var inc = closestEl(e.target, "[data-cartinc]"), dec = closestEl(e.target, "[data-cartdec]"), rem = closestEl(e.target, "[data-cartremove]");
    if (!inc && !dec && !rem) return;
    var row = closestEl(e.target, ".cart-row"); if (!row) return;
    var idx = +row.getAttribute("data-idx"), cart = loadCart();
    if (!cart[idx]) return;
    if (inc) cart[idx].qty = Math.min(99, cart[idx].qty + 1);
    if (dec) cart[idx].qty -= 1;
    if (rem || cart[idx].qty <= 0) cart.splice(idx, 1);
    saveCart(cart); updateBadge(); renderCart();
  });
  var clearBtn = document.getElementById("cartClear");
  if (clearBtn) clearBtn.addEventListener("click", function () { saveCart([]); updateBadge(); renderCart(); });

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
        stickyBar.classList.toggle("show", !x.isIntersecting && x.boundingClientRect.top < 0);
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
