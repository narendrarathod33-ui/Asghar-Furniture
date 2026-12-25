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
    var state = { sub: "all", sort: "popular", q: "" };
    function priceOf(c) {
      var v = parseFloat(c.getAttribute("data-price"));
      return isNaN(v) ? 0 : v;
    }
    function apply() {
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
      }
      searchInput.addEventListener("input", function () {
        state.q = searchInput.value.trim().toLowerCase();
        apply();
      });
      if (state.q) apply();
    }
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
