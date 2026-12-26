# Asgar Furniture — Complete Website Copy (Optimized Static Rebuild)

A complete copy of [asgharfurniture.ae](https://www.asgharfurniture.ae/) (Asghar Furniture, UAE) rebuilt as a fast, lightweight static site — every page, product, blog post and info page from the live store, at the same URL paths.

Custom furniture made in the UAE since 1977 — sofas, beds, dining sets, majlis collections, wardrobes, TV cabinets, curtains, flooring, wallpaper & more.

## What's included (full copy of the live site)

| Content | Count |
|---|---|
| Products (with SKU, AED price, description & specs) | 1,270 |
| Category / collection / deal / subcategory pages | 93 (55 from the live site + 38 local subcategory landings) |
| Blog posts | 144 |
| Info & service pages (About, Contact, FAQ, policies, Flooring/Curtains/Wallpaper/Wall Art enquiries…) | 12 |
| Utility pages (Cart, Checkout, Account, Login, Wishlist, Order Tracking, Search) | 7 |
| Homepage | 1 |
| **Total generated pages** | **1,527** (+ homepage) |

- Every product has its **main photo downloaded locally** (optimized WebP, 620px) and a full product page with description and specifications table parsed from the live product data.
- All **gallery photo URLs** are preserved per product in `data/products.json` (`gallery_images_original`); product pages show thumbnails linking to the full-size originals.
- Blog posts keep their hero photo and full text; About/Contact/enquiries and policy pages keep their text and images.
- Category listings use the exact product lists from the live site's structured data (47 of the 55 live category pages); the 7 deal/sale landing pages render their grids client-side on the live site, so their listings were rebuilt from the matching deal collections (Beds in 999, Sofa in 1999, free-mattress combos…) — see `member_source` in `data/categories.json`.
- Cart/Checkout/Account/Login/Wishlist/Order Tracking are branded placeholder pages (the live versions need the store backend).
- The live site uses subcategory paths (e.g. `living-room/sofas/`) only as breadcrumb routes, so the copy generates proper landing pages for those 38 paths (`member_source: local-subcategory` in `data/categories.json`) listing every product beneath them.

## Master data files (edit here, then rebuild)

| File | Contents |
|---|---|
| `data/products.json` | Every product: name, path, SKU, prices (AED), description, category, local image, all gallery URLs |
| `data/categories.json` | Every category/landing page: name, title, meta description, banner, member product list + source |
| `data/blog.json` | Blog index info + all 144 posts with full text blocks |
| `data/pages.json` | Static/info/service pages with full text blocks |

## Project structure

```
asgar-furniture/
├── index.html                  # Homepage
├── <every live URL path>/index.html   # e.g. beds/, living-room/sofas/<slug>/, blog/<slug>/
├── sitemap.xml                 # Copied from the live site (canonical domain)
├── robots.txt                  # Copied from the live site
├── assets/
│   ├── css/style.css           # Design system (no framework, no webfonts)
│   ├── js/main.js              # Menu, carousels, catalog search filter, forms
│   └── img/                    # Local WebP/SVG images (products/, blog/, pages/, banners/, categories/, features/)
├── data/                       # Master content data (see above)
└── scripts/
    ├── crawl.py                # Snapshot live-site content → structured data
    ├── download_images.py      # Download + optimize images locally
    └── build_site.py           # Generate data/*.json + all HTML pages
```

## Regenerating

```bash
# Full re-copy from the live site (needs network):
python3 scripts/crawl.py && python3 scripts/download_images.py && python3 scripts/build_site.py --refresh

# Rebuild pages from data/*.json only (no network, after editing data):
python3 scripts/build_site.py
```

## Run locally

No build step or dependencies needed (Python 3 + Pillow only for the scripts).

```bash
python3 -m http.server 8000
# then visit http://localhost:8000

# Sandbox preview with cache-busting and automatic reload when core files change:
python3 scripts/preview_server.py --port 8000
```

## Deploy

Plain static files — deploy anywhere:

- **GitHub Pages sandbox:** https://narendrarathod33-ui.github.io/Asghar-Furniture/ — deployed by `.github/workflows/pages.yml` from `arena/8a48ee52-asghar-furniture`. The workflow publishes only public site assets and disables forms, checkout, and indexing on the GitHub domain.
- **Netlify / Vercel:** point at this repo, no build command needed
- **Any web host:** upload the folder contents to the web root

## Optimization notes

No frameworks/jQuery/webfonts, system font stacks, lazy-loaded below-fold images with explicit dimensions, preloaded hero images, local WebP images instead of hotlinking, semantic HTML with SEO meta + JSON-LD (Product/CollectionPage/BreadcrumbList), accessible carousels and forms, fully responsive.

Category and catalog pages include subcategory filter chips (derived from each product's subcategory path) plus sorting — Popular (original order), Price: Low to High, Price: High to Low — handled in `assets/js/main.js` via per-card `data-sub` / `data-price` attributes. All internal links mirror the live site's URL paths (verified against asgharfurniture.ae).

Every image on the site is self-hosted, including all 3,552 product gallery photos (560px WebP under `assets/img/gallery/`, mapped in `data/gallery_map.json`) — no hotlinks to asgharfurniture.ae remain. When re-encoding images, preserve alpha channels: originals with transparency (e.g. enquiry-page icons) must be saved as RGBA or they render as black squares.
