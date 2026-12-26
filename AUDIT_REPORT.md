# Asghar Furniture — sandbox audit and repair

## Scope and safety

- Branch: `arena/8a48ee52-asghar-furniture`.
- The work is sandbox-only. No commit, push, publication, real form submission, production API call, external link check, or live payment was made.
- The verified pre-audit backup remains intact at `/home/user/Asghar-Furniture-backups/20261226-074243/` (archive, patch, manifest, and SHA-256 checksums).
- The live preview is running on port **8000**; use Arena’s preview panel. It is marked `noindex`, disallows crawlers, serves an empty sitemap, blocks source/raw data paths, and returns sandbox-only responses for known API POSTs. The production sitemap and robots files are retained in the checkout.

## Repairs

- Restored the cart-page remove button and SVG; quantity, removal, totals, and badge updates now work. Added keyboard focus management and a focus trap to the mini cart, customization modal, and photo viewer; closed drawers are inert.
- Fixed accessible names and roles for the cart badge, carousels, ratings, and icon buttons. Inline policy/contact/category links are underlined; muted and gold text have stronger contrast. Duplicate testimonial copies are hidden from assistive technology, and the marquee pauses on keyboard focus.
- Preserved the full promotion artwork on mobile instead of cropping it; moved the mobile pause control away from the embedded call to action. Added reduced-motion handling and a local video poster; external YouTube embeds remain click-to-load.
- Repaired navigation/category behavior and product size/color selectors, including dining-set labels and native fallbacks. Added local furniture-package room and Majlis routes.
- Hardened search, enquiry, newsletter, customization, checkout, and coupon handling: local sanitized search data, same-origin requests, timeouts, validation, duplicate-submit guards, sandbox notices, safe checkout redirects, and rounded currency totals. The preview does not forward requests to production.
- Corrected internal links and fragments, category metadata, B2B metadata, structured data, and unsafe target attributes where found. Removed an unverified aggregate rating from homepage structured data.

## Verification

| Check | Result |
| --- | --- |
| Static build | Passed: **1,542 generated pages** plus sitemap/robots; 1,270 products, 93 categories, 22 static pages, 144 blog posts. |
| Offline audit | Passed: **1,544 HTML files**, 89,538 image references, 72,855 lazy images, 7,453 forms, 1,535 sitemap URLs, 9 noindex pages; **zero issues**. |
| Product-size validator | Passed: **1,270 products**, 365 size-enabled products across 17 categories. |
| Browser sandbox suite | Passed: homepage, security headers, slider/reduced motion, mobile hero fit, search, package routes, enquiry, newsletter, customization/uploads, cart/drawer, checkout/delivery/coupon/redirects, and video click-to-load. No external requests reached the network. |
| Responsive/navigation regressions | Passed at **320–1280 px**, including category tiles/arrows, mobile navigation/swipe, desktop dropdowns, and product selectors/native fallback. |
| Automated accessibility | Axe WCAG 2.1 A/AA: **zero reported violations across 14 desktop/mobile states**. Axe still marks gradient/transparent color-contrast cases incomplete; this is not a blanket accessibility certification. |
| Additional contrast check | **30 sampled text/background pairs** at 390 and 1280 px passed their applicable threshold; measured range **5.28:1–15.35:1**. Other gradient surfaces still warrant owner review. |
| Syntax and diff | Passed: JavaScript syntax, Python AST, and `git diff --check`. |

The checkout mock verified Dubai/Al Barsha delivery as 0, Abu Dhabi/Al Ajban as 400, and a 10% coupon on an AED 2,799 cart as AED 2,519.10. All were synthetic tests; no order or payment was created.

## Media

- Optimized 31 images: **3,594,760 bytes saved**.
- Homepage video: **1,908,008 → 308,914 bytes**; 3.02 seconds, 1904×792. The unused audio stream was removed. Compared with the verified original, FFmpeg SSIM was **0.985915** (not a lossless result).
- Generated a local WebP poster: **35,418 bytes**.

## Production limitations / owner follow-up

- No backend is present in this checkout. Real form delivery, upload storage, order persistence, inventory/pricing validation, coupon validation, payment-provider redirects, Apple Pay/PayPal/Tabby availability, webhooks, CSRF, authentication, cookies, rate limiting, and database behavior remain unverified.
- Account, login, wishlist, and order-tracking routes are placeholders. The displayed contact email and telephone were not independently owner-verified.
- External URLs were not checked for reachability, and a production security/accessibility review is still required before launch. The preview blocks production APIs and payments by design.

## Re-run static checks

```bash
python3 -B scripts/build_site.py
python3 -B scripts/audit_site.py
python3 -B scripts/check_product_sizes.py
node --check assets/js/main.js
git diff --check
```
