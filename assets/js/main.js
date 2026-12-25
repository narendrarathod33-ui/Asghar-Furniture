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

/* --- Full-site additions: catalog filter + enquiry form --- */
(function () {
  "use strict";
  /* Catalog live filter (also reads ?q= from the search page) */
  var searchInput = document.getElementById("catalogSearch");
  var grid = document.getElementById("productGrid");
  if (searchInput && grid) {
    var cards = grid.querySelectorAll(".card");
    var countEl = document.getElementById("catalogCount");
    var params = new URLSearchParams(window.location.search);
    if (params.get("q")) searchInput.value = params.get("q");
    function filterCatalog() {
      var q = searchInput.value.trim().toLowerCase();
      var shown = 0;
      cards.forEach(function (card) {
        var name = (card.getAttribute("data-name") || "").toLowerCase();
        var show = !q || name.indexOf(q) !== -1;
        card.style.display = show ? "" : "none";
        if (show) shown++;
      });
      if (countEl) countEl.textContent = "Showing " + shown + " of " + cards.length + " products";
    }
    searchInput.addEventListener("input", filterCatalog);
    if (searchInput.value) filterCatalog();
  }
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
