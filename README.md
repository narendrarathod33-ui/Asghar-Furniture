# Asgar Furniture — Optimized Website

An optimized rebuild of [asgharfurniture.ae](https://www.asgharfurniture.ae/) (Asghar Furniture, UAE) as a fast, lightweight static site.

Custom furniture made in the UAE since 1977 — sofas, beds, dining sets, majlis collections, wardrobes, TV cabinets, curtains, flooring, wallpaper & more.

## What's optimized

Compared to the original WordPress-based store, this rebuild focuses on speed and Core Web Vitals:

- **No frameworks, no jQuery, no page builder** — hand-written HTML/CSS/JS (~15 KB CSS, ~2 KB JS)
- **No webfonts** — system font stacks only, so zero font-download cost and no FOUT/CLS
- **Lazy-loaded images** below the fold (`loading="lazy"`, `decoding="async"`), with explicit `width`/`height` to prevent layout shift
- **Preloaded hero image** (`fetchpriority="high"`) for a fast Largest Contentful Paint
- **Local WebP images** migrated from the live site (~8.6 MB total, served from this repo instead of hotlinking)
- **SEO built in** — semantic HTML, meta/Open Graph/Twitter tags, canonical URL, and JSON-LD structured data (Organization, WebSite, Product ItemList)
- **Accessibility** — skip link, ARIA labels, focusable carousels, `prefers-reduced-motion` support, keyboard-friendly rails
- **Responsive** — mobile menu, adaptive grids, touch-scrollable product rails with arrow controls on desktop

## Project structure

```
asgar-furniture/
├── index.html                 # Homepage (all sections)
├── assets/
│   ├── css/style.css          # Design system (no build step)
│   ├── js/main.js             # Menu, rails, marquee, back-to-top
│   └── img/
│       ├── banners/           # Hero & promotional banners
│       ├── categories/        # Category tiles
│       ├── products/          # Product photos (WebP)
│       ├── blog/              # Blog thumbnails
│       └── features/          # Feature-bar icons (SVG)
└── README.md
```

## Run locally

No build step or dependencies needed. Serve the folder with any static server:

```bash
# Python 3
python3 -m http.server 8000
# then visit http://localhost:8000

# or Node
npx serve .
```

Or simply open `index.html` in a browser.

## Deploy

This is a plain static site — deploy anywhere static files are served:

- **GitHub Pages:** Settings → Pages → Deploy from branch (`main`, `/root`)
- **Netlify / Vercel:** point them at this repo, no build command needed
- **Any web host:** upload the folder contents to the web root

## Content

Product names, AED prices, collections and copy mirror the live store at asgharfurniture.ae. Product/category links point to the corresponding live pages.
