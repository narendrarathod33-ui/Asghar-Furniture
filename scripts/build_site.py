#!/usr/bin/env python3
"""Build the complete static copy of asgharfurniture.ae into this repo.

Pipeline:
  1. scripts/crawl.py            -> /tmp/crawl_data.json   (live-site snapshot)
  2. scripts/download_images.py  -> /tmp/image_map.json    (optimized local images)
  3. scripts/build_site.py       -> data/*.json + every HTML page at the
                                    original URL path (e.g. beds/index.html,
                                    living-room/sofas/<slug>/index.html)

Run step 3 again any time to regenerate from data/*.json (no network needed).
Use --refresh to rebuild data/*.json from the /tmp snapshot files.
"""
import html as htmllib
import json, os, re, sys, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://www.asgharfurniture.ae"
CONTACT_EMAIL = "info@asgharfurniture.ae"  # Already published on the contact page.
DATA_DIR = os.path.join(ROOT, "data")

GALLERY_MAP = {}
_gm_path = os.path.join(DATA_DIR, "gallery_map.json")
if os.path.exists(_gm_path):
    GALLERY_MAP = json.load(open(_gm_path, encoding="utf-8"))

DISCOUNTS = {}
_dm_path = os.path.join(DATA_DIR, "discounts.json")
if os.path.exists(_dm_path):
    DISCOUNTS = json.load(open(_dm_path, encoding="utf-8"))

VARIANTS = {}
_vp_path = os.path.join(DATA_DIR, "variants.json")
if os.path.exists(_vp_path):
    VARIANTS = json.load(open(_vp_path, encoding="utf-8"))

CHECKOUT_AREAS = []
_ca_path = os.path.join(DATA_DIR, "checkout_areas.json")
if os.path.exists(_ca_path):
    CHECKOUT_AREAS = json.load(open(_ca_path, encoding="utf-8"))

def discount_pct(slug):
    d = DISCOUNTS.get(slug)
    if not d:
        return 0
    try:
        p = float(d["price"]); c = float(d["compare"])
        return round((1 - p / c) * 100) if c > p > 0 else 0
    except Exception:
        return 0

NAV_SUBS = {}
PKG_SUBS = [("furniture-packages/signature", "Signature Packages"), ("furniture-packages/luxury", "Luxury Packages"),
            ("furniture-packages/premium", "Premium Packages"), ("furniture-packages/majlis", "Majlis Packages")]

def _compute_nav_subs(categories):
    subs = {"furniture-packages": PKG_SUBS}
    for c in categories:
        p = c["path"]
        if p.count("/") == 1:
            subs.setdefault(p.split("/")[0], []).append((p, c["name"]))
    return subs

STATIC_PATHS = {
    "about", "contact", "cookie-policy", "frequently-asked-questions",
    "privacy-policy", "shipping", "terms-and-conditions", "work-with-us",
    "enquiry/curtains", "enquiry/flooring", "enquiry/wall-art", "enquiry/wallpapers",
    "furniture-packages", "furniture-packages/signature", "furniture-packages/luxury",
    "furniture-packages/premium", "asghar-rewards", "awards", "b2b-services",
    "custom-furniture", "free-interior-services", "new-arrival",
}
PROMO_NO_EXPAND = {
    "asghar-deal", "bed-deals", "sofa-deals", "armchair-deals", "sale-50-off",
    "sale-upto-70-off", "deal-of-the-week", "in-store-exclusives",
    "sofa-price-above-2399", "new-arrival", "shop-catalog",
}
PROMO_RENDER_BLOCKS = {
    "asghar-deal", "new-arrival", "in-store-exclusives", "sale-50-off",
    "sale-upto-70-off", "bed-deals", "sofa-deals", "bed-room/beds/wooden-beds",
}
UTILITY_PAGES = [
    ("cart", "Cart", "Your cart is empty. Browse the catalog and add furniture you love — online checkout is part of the live store experience."),
    ("checkout", "Checkout", "Checkout on the live store is handled securely at asgharfurniture.ae. This static copy keeps the page structure ready for a future checkout integration."),
    ("account", "My Account", "Account sign-in and order history are handled by the live store. This placeholder keeps the page in the copy of the site."),
    ("login", "Login", "Sign in to the live Asghar Furniture store to manage your account, wishlist and orders."),
    ("wishlist", "Wishlist", "Items you save to your wishlist will appear here. Browse the catalog to start collecting ideas."),
    ("order-tracking", "Order Tracking", "Track your Asghar Furniture delivery with the order number from your confirmation. This static copy keeps the tracking page structure ready for integration."),
    ("search", "Search", "Search the full Asghar Furniture catalog by product name."),
    ("customization/thank-you", "Thank You", "We have received your request. Our team will contact you shortly to confirm the details."),
]
NAME_OVERRIDES = {
    "bed-room": "Bedroom", "living-room": "Living Room",
    "arabic-majlis-collection": "Arabic / Majlis Collection",
    "kids-furniture": "Kids Furniture", "tv-cabinets": "TV Cabinets",
    "beds": "Beds", "sofas": "Sofas", "dining-sets": "Dining Sets",
    "sectional-sofas": "Sectional Sofas", "wall-panel-beds": "Wall Panel Beds",
    "new-arrival": "New Arrivals", "shop-catalog": "Shop Catalog",
    "storage-furniture": "Storage Furniture", "home-office": "Home Office",
    "kids-bed": "Kids Beds", "bedroom-sets": "Bedroom Sets",
}

DEFAULT_CATEGORY_HERO = "assets/img/banners/category-default.webp"
NEW_ARRIVALS_HERO = "assets/img/banners/new-arrivals-hero.webp"
NEW_ARRIVALS_COPY = "Be the first to explore our latest pieces, freshly added to the collection."
NEW_ARRIVALS_ALT = "A selection of new sofas and accent chairs"
SHIPPING_HERO = "assets/img/pages/asgharfurniture-delivery-vehicle.webp"
SHIPPING_COPY = "Free shipping across the UAE."
SHIPPING_ALT = "Asghar Furniture delivery truck in Dubai"
CATEGORY_HERO_IMAGES = {
    "bed-room": "assets/img/banners/bedroom.webp",
    "living-room": "assets/img/banners/living-room.webp",
    "arabic-majlis-collection": "assets/img/categories/majlis-collection.webp",
    "kids-furniture": "assets/img/categories/kids-furniture.webp",
    "new-arrivals": NEW_ARRIVALS_HERO,
    "tv-cabinets": "assets/img/banners/tv-cabinet.webp",
    "accent-arm-chairs": "assets/img/products/swiveldrum-accent-chair.webp",
    "bar-chairs": "assets/img/products/silex-bar-stool.webp",
    "bed-deals": "assets/img/products/dovetail-bed.webp",
    "bedroom-sets": "assets/img/products/jupiter-5-piece-bedroom-set.webp",
    "beds": "assets/img/products/dovetail-bed.webp",
    "bunk-beds": "assets/img/products/bliss-upholstered-bunk-bed.webp",
    "center-tables": "assets/img/products/kallixsquare-center-table.webp",
    "chaise-lounges": "assets/img/products/arik-chaise-lounge.webp",
    "chest-of-drawers": "assets/img/products/merrowwood-chest.webp",
    "computer-study-desks": "assets/img/products/vergeedge-desk.webp",
    "console-and-sideboards": "assets/img/products/xrail-console.webp",
    "cushions": "assets/img/products/scarlet-filled-cushion.webp",
    "daybeds": "assets/img/products/linearspan-daybed.webp",
    "dining-chairs": "assets/img/products/kanso-dining-chair.webp",
    "dining-sets": "assets/img/products/luxora-dining.webp",
    "dining-tables": "assets/img/products/obsidian-dining-table.webp",
    "dressing-tables": "assets/img/products/tierflute-vanity.webp",
    "home-office": "assets/img/products/calmcraft-home-office.webp",
    "kids-bed": "assets/img/products/rainbowguard-kids-bed.webp",
    "loveseats": "assets/img/products/cambre-loveseat.webp",
    "mattresses": "assets/img/products/soothe-bt-21cm-mattress.webp",
    "mirrors": "assets/img/products/crowngrid-mirror.webp",
    "nest-of-tables": "assets/img/products/ardyn-nesting-trio.webp",
    "nightstands": "assets/img/products/calmcase-nightstand.webp",
    "ottomans": "assets/img/products/walden-square-ottoman.webp",
    "partitions": "assets/img/products/illumeaslat-divider.webp",
    "sectional-sofas": "assets/img/products/dualis-sofa-bed.webp",
    "shoe-cabinets": "assets/img/products/crestline-shoe-bench.webp",
    "sofa-deals": "assets/img/products/spindleroll-sofa.webp",
    "sofas": "assets/img/products/spindleroll-sofa.webp",
    "storage-cabinets": "assets/img/products/cresta-storage-cabinet.webp",
    "storage-furniture": "assets/img/products/cresta-storage-cabinet.webp",
    "wall-panel-beds": "assets/img/products/vestonpanel-bed.webp",
    "wardrobes": "assets/img/products/archevia-wardrobe.webp",
}

# ---------------------------------------------------------------- helpers
def esc(s):
    return htmllib.escape(str(s or ""), quote=True)

def policy_text(s):
    """Link the existing contact email without interpreting any other stored HTML."""
    text = str(s or "").replace("[email protected]", CONTACT_EMAIL)
    pieces = re.split(r"(" + re.escape(CONTACT_EMAIL) + r")", text)
    return "".join(f'<a href="mailto:{CONTACT_EMAIL}">{esc(piece)}</a>' if piece == CONTACT_EMAIL else esc(piece) for piece in pieces)

def category_description(cat):
    if cat.get("meta_description"):
        return cat["meta_description"]
    name = cat.get("name") or humanize(cat["path"].split("/")[-1])
    return f"Explore {name} at Asghar Furniture in the UAE. Browse designs and find furniture for your space."

def clean_text(s):
    s = str(s or "")
    s = s.replace("\\n", "\n").replace("\\t", " ").replace("\\r", "")
    s = htmllib.unescape(s).replace("\xa0", " ")
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in s.split("\n")]
    return "\n".join([ln for ln in lines if ln])

def humanize(slug):
    if slug in NAME_OVERRIDES:
        return NAME_OVERRIDES[slug]
    words = slug.replace("-", " ").split()
    out = []
    for w in words:
        if w.lower() in ("tv",):
            out.append("TV")
        elif w.lower() == "ae":
            out.append("AE")
        else:
            out.append(w[:1].upper() + w[1:])
    return " ".join(out)

def fmt_price(v):
    try:
        return f"{float(v):,.2f}"
    except Exception:
        return str(v)

def price_html(low, high):
    if high and str(high) != str(low):
        return f'<span class="from">From</span> <span class="aed">AED</span> {fmt_price(low)}'
    return f'<span class="aed">AED</span> {fmt_price(low)}'

def parse_description(desc):
    """Split a product description into prose paragraphs + spec pairs."""
    text = " ".join(clean_text(desc).split())
    m = re.search(r"\bDescriptions?\b\s*[:\-]?\s*", text)
    prose, rest = text, ""
    if m and m.start() >= 40:
        prose, rest = text[:m.start()].strip(), text[m.end():].strip()
    # cut trailing 'Browse More ...' link lists
    rest = re.split(r"\bBrowse More\b", rest)[0].strip()
    prose = re.split(r"\bBrowse More\b", prose)[0].strip()
    specs = []
    notes = []
    if rest:
        known = ["Headboard Height from Floor", "Overall Dimensions", "Overall Size",
                 "Set Includes", "Table Size", "Customization", "Customisation",
                 "Materials", "Material", "Upholstery", "Dimensions", "Colors",
                 "Colours", "Color", "Colour", "Sizes", "Size", "Style", "Finish",
                 "Fabric", "Warranty", "Seat Height", "Product Type", "Type"]
        known.sort(key=len, reverse=True)
        pat = r"(?:(?<=\s)|^)(" + "|".join(re.escape(k) for k in known) + r"):\s*"
        matches = list(re.finditer(pat, rest))
        if not matches:  # generic fallback for unusual spec labels
            matches = list(re.finditer(r"(?:^|\s)([A-Z][A-Za-z0-9 /&\-]{1,45}?):\s+", rest))
            pairs = []
            for i, mm in enumerate(matches):
                key = mm.group(1).strip()
                if len(key.split()) > 6:
                    continue
                end = matches[i + 1].start() if i + 1 < len(matches) else len(rest)
                pairs.append((key, rest[mm.end():end].strip(" ;")))
            specs = [(k, v) for k, v in pairs if v]
        else:
            for i, mm in enumerate(matches):
                end = matches[i + 1].start() if i + 1 < len(matches) else len(rest)
                val = rest[mm.end():end].strip(" ;")
                if "Custom Sizes Available Upon Request" in val:
                    val = val.split("Custom Sizes Available Upon Request")[0].strip(" ;")
                    notes.append("Custom Sizes Available Upon Request")
                if val:
                    specs.append((mm.group(1).strip(), val))
    note_text = "; ".join(notes)
    if not specs:
        return prose, specs, rest
    return prose, specs, note_text

# ---------------------------------------------------------------- data prep
def seg_match(p_path, page_path):
    psegs = p_path.split("/")
    segs = page_path.split("/")
    if len(segs) == 1:
        return page_path in psegs
    return p_path.startswith(page_path + "/")

def subcategory_for(p_path, page_path):
    """Subcategory path of a product relative to a category page."""
    segs = p_path.split("/")
    page_segs = page_path.split("/")
    if p_path.startswith(page_path + "/"):
        i = len(page_segs) - 1
    elif len(page_segs) == 1 and page_segs[0] in segs:
        i = segs.index(page_segs[0])
    else:
        return page_path
    if len(segs) > i + 2:
        return "/".join(segs[:i + 2])
    return "/".join(segs[:i + 1])

def category_hero(path, banner="", members=(), prod_by_path=None):
    """Use a collection's own image, then a representative product from it."""
    if path in ("new-arrival", "new-arrivals"):
        return NEW_ARRIVALS_HERO
    if banner and banner != DEFAULT_CATEGORY_HERO:
        return banner
    slug = path.rsplit("/", 1)[-1]
    if slug in CATEGORY_HERO_IMAGES:
        return CATEGORY_HERO_IMAGES[slug]
    if path in ("shop-catalog", "asghar-deal"):
        return DEFAULT_CATEGORY_HERO
    for member in members or ():
        product = member if isinstance(member, dict) else (prod_by_path or {}).get(member, {})
        if product.get("image"):
            return product["image"]
    return DEFAULT_CATEGORY_HERO


def category_hero_fit(image):
    if image.startswith(("assets/img/banners/", "assets/img/categories/", "assets/img/pages/", "assets/img/pages2/")):
        return "cover"
    return "contain"


def fallback_members(page_path, products):
    deal_segs = {"beds-in-999", "sofa-in-1999", "bed-with-free-mattress",
                 "beds-combo-deals", "tv-cabinets-deal", "premium-sofa-deals"}
    def by_seg(segset):
        return [p["path"] for p in products if any(s in segset for s in p["path"].split("/"))]
    if page_path == "shop-catalog":
        return [p["path"] for p in products], "catalog-all"
    if page_path == "bed-deals":
        return by_seg({"beds"}), "fallback-beds"
    if page_path == "sofa-deals":
        return by_seg({"sofas", "sectional-sofas"}), "fallback-sofas"
    if page_path in ("asghar-deal", "sale-50-off", "sale-upto-70-off", "in-store-exclusives"):
        return by_seg(deal_segs), "fallback-deal-collections"
    if page_path == "new-arrival":
        return [p["path"] for p in products if p["path"].startswith("new-arrivals/")], "fallback-new-arrivals"
    return [p["path"] for p in products if seg_match(p["path"], page_path)], "fallback-segment"

def prepare_data():
    crawl = json.load(open("/tmp/crawl_data.json", encoding="utf-8"))
    imap = json.load(open("/tmp/image_map.json", encoding="utf-8"))
    R = crawl["results"]
    prod_img, blog_img, page_img = imap["products"], imap["blog"], imap["pages"]

    products = []
    for r in R:
        if r["kind"] != "product":
            continue
        p = r["product"]
        segs = r["path"].split("/")
        products.append({
            "name": clean_text(p["name"]),
            "path": r["path"],
            "slug": segs[-1],
            "parent_path": "/".join(segs[:-1]),
            "sku": p.get("sku", ""),
            "category_label": p.get("category_label", ""),
            "price": str(p.get("price", "")),
            "price_high": str(p.get("price_high") or p.get("price", "")),
            "offer_count": p.get("offer_count", 1),
            "description": clean_text(p.get("description", "")),
            "image": prod_img.get(r["path"], ""),
            "main_image_original": (p.get("images") or [""])[0],
            "gallery_images_original": p.get("images") or [],
            "url": r["url"],
            "title": r["title"],
        })

    def banner_local(cands):
        default = DEFAULT_CATEGORY_HERO
        for c in cands or []:
            if "category-default" in c:
                return default
            if c in page_img:
                return page_img[c]
            base = os.path.basename(c).rsplit(".", 1)[0]
            for sub in ("banners", "categories"):
                d = os.path.join(ROOT, "assets/img", sub)
                if os.path.isdir(d):
                    for f in os.listdir(d):
                        if os.path.splitext(f)[0].lower() == base.lower():
                            return f"assets/img/{sub}/{f}"
            return default
        return default

    def blocks_with_local(blocks):
        out = []
        for b in blocks or []:
            nb = dict(b)
            if nb["t"] == "img":
                nb["local"] = page_img.get(nb.get("src", ""), "")
            out.append(nb)
        return out

    categories, pages = [], []
    products_by_path = {p["path"]: p for p in products}
    blog_index_rec = None
    for r in R:
        if r["kind"] != "page":
            continue
        path = r["path"]
        if path == "blog":
            blog_index_rec = r
            continue
        if path == "":
            continue
        if path in STATIC_PATHS:
            h1 = next((b["text"] for b in r.get("blocks", []) if b["t"] == "h1"), "")
            pages.append({
                "path": path,
                "name": h1 or humanize(path.split("/")[-1]),
                "title": r["title"], "meta_description": r["meta_description"],
                "banner": banner_local(r.get("banner_candidates", [])),
                "blocks": blocks_with_local(r.get("blocks", [])),
            })
            continue
        # category / landing page
        h1 = next((b["text"] for b in r.get("blocks", []) if b["t"] == "h1"), "")
        name = r.get("collection_name") or h1 or humanize(path.split("/")[-1])
        members, source = [], "none"
        ld = [re.sub(r"^https://www\.asgharfurniture\.ae/", "", m["url"]).strip("/")
              for m in r.get("members", [])]
        anch = [re.sub(r"^https://www\.asgharfurniture\.ae/", "", m).strip("/")
                for m in r.get("anchor_members", [])]
        valid = {p["path"] for p in products}
        if path == "shop-catalog":
            members = [p["path"] for p in products]
            source = "catalog-all"
        elif ld:
            members = [x for x in ld if x in valid]
            source = "collection-schema"
        elif anch:
            members = [x for x in anch if x in valid]
            source = "page-links"
        if not members:
            members, source = fallback_members(path, products)
        elif path not in PROMO_NO_EXPAND:
            extra = [p["path"] for p in products
                     if seg_match(p["path"], path) and p["path"] not in set(members)]
            if extra:
                members = members + extra
                source += "+segment"
        banner = banner_local(r.get("banner_candidates", []))
        categories.append({
            "path": path, "name": name, "title": r["title"],
            "meta_description": r["meta_description"],
            "banner": category_hero(path, banner, members, products_by_path),
            "members": members, "member_source": source,
            "blocks": blocks_with_local(r.get("blocks", [])),
        })

    # Subcategory breadcrumb paths (e.g. living-room/sofas) are not sitemap pages
    # on the live site; generate local landings so breadcrumbs/links resolve.
    existing_cat_paths = {c["path"] for c in categories}
    prefixes = set()
    for p in products:
        segs = p["path"].split("/")
        for i in range(2, len(segs)):
            prefixes.add("/".join(segs[:i]))
    for pre in sorted(prefixes - existing_cat_paths):
        name = humanize(pre.split("/")[-1])
        members = [p["path"] for p in products if p["path"].startswith(pre + "/")]
        categories.append({
            "path": pre, "name": name,
            "title": f"{name} | Asghar Furniture",
            "meta_description": "", "banner": category_hero(pre, members=members, prod_by_path=products_by_path),
            "members": members, "member_source": "local-subcategory", "blocks": [],
        })

    posts = []
    for r in R:
        if r["kind"] != "blog":
            continue
        blocks = blocks_with_local(r.get("blocks", []))
        h1 = next((b["text"] for b in blocks if b["t"] == "h1"), "")
        title = h1 or re.sub(r"\s*\|.*$", "", r["title"]).strip()
        posts.append({
            "path": r["path"], "slug": r["path"].split("/")[-1],
            "title": title, "meta_description": r["meta_description"],
            "hero_image": blog_img.get(r["path"], ""),
            "blocks": blocks,
        })

    os.makedirs(DATA_DIR, exist_ok=True)
    json.dump(products, open(os.path.join(DATA_DIR, "products.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(categories, open(os.path.join(DATA_DIR, "categories.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(pages, open(os.path.join(DATA_DIR, "pages.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump({
        "index": {"title": blog_index_rec["title"] if blog_index_rec else "Blog | Asghar Furniture",
                  "meta_description": blog_index_rec["meta_description"] if blog_index_rec else "",
                  "banner": banner_local(blog_index_rec.get("banner_candidates", [])) if blog_index_rec else "assets/img/banners/category-default.webp"},
        "posts": posts,
    }, open(os.path.join(DATA_DIR, "blog.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"data prepared: {len(products)} products, {len(categories)} categories, {len(pages)} static pages, {len(posts)} posts")

def load_data():
    products = json.load(open(os.path.join(DATA_DIR, "products.json"), encoding="utf-8"))
    categories = json.load(open(os.path.join(DATA_DIR, "categories.json"), encoding="utf-8"))
    NAV_SUBS.update(_compute_nav_subs(categories))
    pages = json.load(open(os.path.join(DATA_DIR, "pages.json"), encoding="utf-8"))
    blog = json.load(open(os.path.join(DATA_DIR, "blog.json"), encoding="utf-8"))
    return products, categories, pages, blog

# ---------------------------------------------------------------- templates
FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
           "%3Crect width='64' height='64' rx='12' fill='%231c1a17'/%3E%3Ctext x='32' y='44' "
           "font-family='Georgia,serif' font-size='36' fill='%23c9a35c' text-anchor='middle'%3EA%3C/text%3E%3C/svg%3E")

def prefix_for(path):
    segs = [s for s in path.split("/") if s]
    return "../" * len(segs) if segs else "./"

def head_html(title, meta_desc, path, prefix, og_image="", ld=None):
    canon = f"{BASE}/{path}/" if path else f"{BASE}/"
    robots = "noindex, follow" if path in {u[0] for u in UTILITY_PAGES} else "index, follow"
    og_img = og_image or f"{BASE}/assets/img/banners/category-default.webp"
    ld_html = ""
    if ld:
        graphs = ld if isinstance(ld, list) else [ld]
        for g in graphs:
            ld_html += ('\n  <script type="application/ld+json">\n  '
                        + json.dumps(g, ensure_ascii=False).replace("</", "<\\/") + "\n  </script>")
    return f"""<meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc((meta_desc or '')[:320])}">
  <meta name="robots" content="{robots}">
  <link rel="canonical" href="{esc(canon)}">
  <meta name="theme-color" content="#1c1a17">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="Asghar Furniture">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc((meta_desc or '')[:300])}">
  <meta property="og:url" content="{esc(canon)}">
  <meta property="og:image" content="{esc(og_img)}">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="icon" href="{FAVICON}">
  <link rel="stylesheet" href="{prefix}assets/css/style.css">{ld_html}"""

def header_html(prefix):
    nav = [("living-room", "Living Room"), ("bed-room", "Bedroom"), ("dining-sets", "Dining Sets"),
           ("arabic-majlis-collection", "Majlis"), ("kids-furniture", "Kids Furniture"),
           ("furniture-packages", "Furniture Packages"), ("new-arrival", "New Arrivals"), ("asghar-deal", "Deals")]
    def _nav_item(p, t):
        deal = ' class="nav-deal"' if p == "asghar-deal" else ""
        subs = NAV_SUBS.get(p) or []
        sub_html = ""
        if subs:
            items = "".join(f'<a href="{prefix}{sp}/">{esc(sn)}</a>' for sp, sn in subs)
            sub_html = f'<span class="nav-sub">{items}</span>'
        return f'<span class="nav-item"><a href="{prefix}{p}/"{deal}>{esc(t)}</a>{sub_html}</span>'
    links = "\n        ".join(_nav_item(p, t) for p, t in nav)
    _ic = lambda f: f'<img src="{prefix}assets/img/header-opt/{f}" alt="" width="18" height="18" aria-hidden="true">'
    return f"""<a class="skip-link" href="#main">Skip to main content</a>
  <div class="announce" role="region" aria-label="Promotion">
    <a href="{prefix}asghar-deal/">🎄 Christmas Sale — up to 50% off selected furniture</a>
    <span class="announce-links"><a href="{prefix}custom-furniture/">Custom Furniture</a><a href="{prefix}free-interior-services/">Free Interior Services</a><a href="{prefix}b2b-services/">B2B Services</a></span>
  </div>
  <header class="site-header" id="siteHeader">
    <div class="container header-inner">
      <button class="menu-btn" id="menuBtn" aria-label="Open menu" aria-expanded="false" aria-controls="mainNav">
        <span></span><span></span><span></span>
      </button>
      <a class="logo" href="{prefix}" aria-label="Asghar Furniture — home">
        <img class="site-logo" src="{prefix}assets/img/logo.svg" alt="Asghar Furniture" width="132" height="62">
      </a>
      <form class="hdr-search" id="hdrSearch" action="{prefix}search/" method="get" role="search">
        <div class="hdr-search-box">
          {_ic("01_Search.svg")}
          <input type="search" name="q" id="hdrSearchInput" placeholder="Search products…" aria-label="Search products" autocomplete="off" maxlength="100">
        </div>
        <div class="hdr-suggest" id="hdrSuggest" hidden></div>
      </form>
      <nav class="main-nav" id="mainNav" aria-label="Primary">
        {links}
      </nav>
      <div class="header-actions">
        <button type="button" class="hdr-action hdr-search-btn" id="hdrSearchBtn" aria-label="Search">{_ic("01_Search.svg")}<span>Search</span></button>
        <a class="hdr-action hdr-mini" href="{prefix}contact/" aria-label="Store Locator">{_ic("01_Location.svg")}<span>Store Locator</span></a>
        <a class="hdr-action hdr-mini" href="tel:800274427" aria-label="Call 800274427">{_ic("01_Phone.svg")}<span>800274427</span></a>
        <a class="hdr-action" href="{prefix}wishlist/" aria-label="Wishlist">{_ic("01_Like.svg")}<span>Wishlist</span></a>
        <a class="hdr-action" href="{prefix}account/" aria-label="Account">{_ic("01_User.svg")}<span>Account</span></a>
        <a class="hdr-action" href="{prefix}cart/" aria-label="Cart">{_ic("01_Shopping.svg")}<span>Cart</span> <span class="cart-badge" id="cartCount" aria-hidden="true" hidden>0</span></a>
      </div>
    </div>
  </header>
  <div class="m-search" id="mobileSearch" hidden role="dialog" aria-modal="true" aria-label="Search">
    <form class="m-search-form" id="mSearchForm" action="{prefix}search/" method="get" role="search">
      <div class="hdr-search-box">
        {_ic("01_Search.svg")}
        <input type="search" name="q" id="mSearchInput" placeholder="Search products…" aria-label="Search products" autocomplete="off" maxlength="100">
      </div>
      <button type="submit" class="m-search-go">Search</button>
      <button type="button" class="m-search-close" id="mSearchClose" aria-label="Close search">✕</button>
    </form>
    <div class="hdr-suggest m-suggest" id="mSuggest" hidden></div>
  </div>"""

def footer_html(prefix):
    # Official footer (desktop grid + mobile accordion), structure/links/imagery
    # matched to the live site footer.
    bedrooms = [("wall-panel-beds", "Wall Panel Beds"), ("beds", "Beds"), ("chest-of-drawers", "Chests Of Drawers"),
                ("mirrors", "Mirrors"), ("dressing-tables", "Dressing Tables"), ("ottomans", "Ottomans"),
                ("shoe-cabinets", "Shoe Cabinets"), ("bunk-beds", "Bunk Beds"), ("bedroom-sets", "Bedroom Sets"),
                ("wardrobes", "Wardrobes"), ("computer-study-desks", "Study Desks"), ("mattresses", "Mattresses"),
                ("nightstands", "Nightstands")]
    living = [("arabic-majlis-collection", "Arabic / Majlis Collection"), ("sofas", "Sofas"),
              ("accent-arm-chairs", "Accent / Arm Chairs"), ("chaise-lounges", "Chaises"),
              ("sectional-sofas", "Sectional Sofas"), ("daybeds", "Daybeds"), ("nest-of-tables", "Nest of Tables"),
              ("cushions", "Cushions"), ("dining-tables", "Dining Tables"), ("loveseats", "Loveseats"),
              ("tv-cabinets", "TV Cabinets"), ("bar-chairs", "Bar Chairs"), ("dining-sets", "Dining Sets")]
    quick = [("furniture-packages", "Furniture Packages"), ("blog", "Blogs"), ("storage-furniture", "Storage Furniture"),
             ("enquiry/curtains", "Curtain"),
             ("blog/how-to-design-your-dream-home-with-bespoke-furniture-create-an-unparalleled-space", "Bespoke Furniture"),
             ("enquiry/flooring", "Flooring"), ("order-tracking", "Track your order"),
             ("enquiry/wallpapers", "Wallpaper"), ("home-office", "Home Office"), ("asghar-deal", "Christmas Deals"),
             ("new-arrival", "New Arrivals"), ("kids-furniture", "Kids Furniture"), ("partitions", "Partitions")]
    company = [("asghar-rewards", "Asghar Rewards"), ("terms-and-conditions", "Terms and Conditions"),
               ("awards", "Awards"), ("privacy-policy", "Privacy Policy"), ("cookie-policy", "Cookie Policy"),
               ("shipping", "Shipping"), ("work-with-us", "Work with Us"), ("about", "About Us"),
               ("frequently-asked-questions", "FAQs"), ("contact", "Contact Us"),
               ("b2b-services", "B2B Services"), ("free-interior-services", "Free Interior Services")]
    socials = [("https://www.facebook.com/asgharfurnitureuae/", "facebook.png", "Facebook"),
               ("https://www.instagram.com/asgharfurniture/", "instagram.png", "Instagram"),
               ("https://x.com/AsgharFurniture", "x.png", "X (Twitter)"),
               ("https://www.youtube.com/@asgharfurniture920", "youtube.png", "YouTube"),
               ("https://www.tiktok.com/@asgharfurniturellc", "tik-tok.png", "TikTok"),
               ("https://www.linkedin.com/company/asghar-furniture/", "linkedin.png", "LinkedIn"),
               ("https://www.pinterest.com/asgharfurnituretrading/_created/", "pinterest.png", "Pinterest"),
               ("https://www.snapchat.com/@asgharfurni1977", "Untitled-design-2.png", "Snapchat")]
    def _links(items):
        return "".join(f'<li><a href="{prefix}{p}/">{esc(t)}</a></li>' for p, t in items)
    def _col(title, href, items):
        head = f'<h4><a href="{prefix}{href}/">{esc(title)}</a></h4>' if href else f"<h4>{esc(title)}</h4>"
        return f'<div class="af-col">{head}<ul>{_links(items)}</ul></div>'
    def _acc(title, items):
        return f'<details class="af-acc"><summary class="af-acc-head">{esc(title)}<span class="af-acc-icon" aria-hidden="true">+</span></summary><ul class="af-acc-list">{_links(items)}</ul></details>'
    def _nl():
        return (f'<form class="nl-form" action="{prefix}api/newsletter/subscribe" method="post">'
                f'<div class="af-nl-row"><input class="nl-email" type="email" name="email" placeholder="Your email address" aria-label="Email address" autocomplete="email" maxlength="254" required>'
                f'<button class="nl-btn" type="submit">SIGN UP</button></div>'
                f'<label class="af-nl-consent"><input class="nl-agree" type="checkbox" name="agree" required>'
                f'<span class="af-nl-consent-text">By signing up you agree to our <a href="{prefix}terms-and-conditions/">Terms and Conditions</a> and have read our <a href="{prefix}privacy-policy/">Privacy Policy</a>.</span></label>'
                f'<p class="af-nl-msg" role="status" aria-live="polite" hidden></p></form>')
    def _socials():
        return "".join(f'<a href="{u}" target="_blank" rel="noopener noreferrer" class="af-social-link" aria-label="{a}" title="{a}"><img src="{prefix}assets/img/footer-opt/{img}" alt="{a}" width="18" height="18" loading="lazy"></a>' for u, img, a in socials)
    def _partners():
        return (f'<div class="af-partners-left">'
                f'<a href="https://www.noon.com/uae-en/asghar_furniture/" target="_blank" rel="noopener noreferrer"><img src="{prefix}assets/img/footer-opt/noon-ae.webp" alt="Noon" width="140" height="64" loading="lazy"></a>'
                f'<a href="https://www.amazon.ae/s?k=asghar+furniture&amp;crid=LH9O9H7DE8B7&amp;sprefix=asghar+furniture%2Caps%2C155&amp;ref=nb_sb_noss_1" target="_blank" rel="noopener noreferrer"><img src="{prefix}assets/img/footer-opt/Amazon.webp" alt="Amazon" width="140" height="64" loading="lazy"></a>'
                f'<a href="https://www.fazaa.ae/offers/view/asghar-furniture" target="_blank" rel="noopener noreferrer"><img src="{prefix}assets/img/footer-opt/Fazaa.webp" alt="Fazaa" width="140" height="64" loading="lazy"></a></div>'
                f'<div></div>'
                f'<div class="af-partners-right"><a href="{prefix}awards/" target="_blank" rel="noopener noreferrer"><img src="{prefix}assets/img/footer-opt/Certificates.webp" alt="Certificates" width="360" height="64" loading="lazy"></a></div>')
    wa_svg = '<svg viewBox="0 0 24 24" width="26" height="26" fill="#fff" aria-hidden="true"><path d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413Z"/></svg>'
    return f"""<footer class="af-footer">
    <section class="af-nl-wrap" aria-label="Newsletter signup"><div class="af-nl-inner">
      <h3 class="af-nl-title">Sign up to our newsletter</h3>
      <p class="af-nl-sub">Get the latest news and special offers</p>
      {_nl()}
    </div></section>
    <section class="af-partners-wrap">
      <p class="af-partners-title">PARTNERED WITH</p>
      <div class="af-partners-row">{_partners()}</div>
    </section>
    <section class="af-grid">
      <div class="af-brand">
        <div><a href="{prefix}" aria-label="Asghar Furniture"><img src="{prefix}assets/img/footer-opt/AF-Logo.png" alt="Asghar Furniture" width="240" height="120" loading="lazy"></a></div>
        <div class="af-brand-div"></div>
        <div><a href="{prefix}awards/"><img src="{prefix}assets/img/footer-opt/Footer-Logos-1.webp" alt="Awards &amp; Years" width="240" height="120" loading="lazy"></a></div>
        <div class="af-brand-div"></div>
        <div class="af-app-badges">
          <a href="https://apps.apple.com/us/app/asghar-furniture/id6758392207" target="_blank" rel="noopener noreferrer" aria-label="Download on the App Store" title="Download on the App Store"><img src="{prefix}assets/img/footer-opt/App-Store.webp" alt="Download on the App Store" loading="lazy"></a>
          <a href="https://play.google.com/store/apps/details?id=com.asgharfurniture.app" target="_blank" rel="noopener noreferrer" aria-label="Get it on Google Play" title="Get it on Google Play"><img src="{prefix}assets/img/footer-opt/Google-play.webp" alt="Get it on Google Play" loading="lazy"></a>
        </div>
      </div>
      {_col("Bedrooms", "bed-room", bedrooms)}
      {_col("Living Rooms", "living-room", living)}
      {_col("Quick Links", None, quick)}
      {_col("Company", None, company)}
    </section>
    <section class="af-bottom">
      <div class="af-payments"><img src="{prefix}assets/img/footer-opt/Payments-2.webp" alt="Payment Methods" width="260" height="36" loading="lazy"></div>
      <div class="af-follow"><span class="af-follow-label">FOLLOW US</span><div class="af-socials">{_socials()}</div></div>
      <div class="af-copy">© Copyright 2026 Asghar Furniture LLC – All Rights Reserved.</div>
    </section>
  </footer>
  <div class="af-footer-m">
    <section class="af-nl-wrap" aria-label="Newsletter signup"><div class="af-nl-inner">
      <h3 class="af-nl-title">Sign up to our newsletter</h3>
      <p class="af-nl-sub">Get the latest news and special offers</p>
      {_nl()}
    </div></section>
    <section class="af-m-partners">
      <p class="af-partners-title">PARTNERED WITH</p>
      <div class="af-m-partners-row">{_partners()}</div>
    </section>
    <div class="af-m-brand">
      <a href="{prefix}" aria-label="Asghar Furniture"><img src="{prefix}assets/img/footer-opt/AF-Logo.png" alt="Asghar Furniture" width="200" height="94" loading="lazy"></a>
      <div class="af-m-app-badges">
        <a href="https://apps.apple.com/us/app/asghar-furniture/id6758392207" target="_blank" rel="noopener noreferrer" aria-label="Download on the App Store"><img src="{prefix}assets/img/footer-opt/App-Store.webp" alt="Download on the App Store" loading="lazy"></a>
        <a href="https://play.google.com/store/apps/details?id=com.asgharfurniture.app" target="_blank" rel="noopener noreferrer" aria-label="Get it on Google Play"><img src="{prefix}assets/img/footer-opt/Google-play.webp" alt="Get it on Google Play" loading="lazy"></a>
      </div>
    </div>
    <div class="af-m-accs">
      {_acc("Bedrooms", bedrooms)}
      {_acc("Living Rooms", living)}
      {_acc("Quick Links", quick)}
      {_acc("Company", company)}
    </div>
    <div class="af-m-bottom">
      <img class="af-m-payments" src="{prefix}assets/img/footer-opt/Payments-2.webp" alt="Payment Methods" width="260" height="36" loading="lazy">
      <div class="af-follow"><span class="af-follow-label">FOLLOW US</span><div class="af-socials">{_socials()}</div></div>
      <p class="af-m-copy">© Copyright 2026 Asghar Furniture LLC – All Rights Reserved.</p>
    </div>
  </div>
  <a class="wa-fab" href="https://wa.me/971800274427?text=Hi%20Asghar%20Furniture%2C%20I%20have%20a%20question." target="_blank" rel="noopener noreferrer" aria-label="Chat with us on WhatsApp">{wa_svg}</a>
  <div class="mini-overlay" id="miniOverlay" hidden></div>
  <aside class="mini-drawer" id="miniDrawer" aria-hidden="true" role="dialog" aria-modal="true" aria-label="Mini cart" tabindex="-1" inert>
    <div class="mini-handle" aria-hidden="true"></div>
    <div class="mini-topbar">
      <div class="mini-titlearea"><div class="mini-htitle">Your cart</div><div class="mini-subtitle" id="miniSubtitle">Cart is empty</div></div>
      <button type="button" class="mini-close" id="miniClose" aria-label="Close"><svg viewBox="0 0 16 16" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="m4 4 8 8m0-8-8 8"/></svg></button>
    </div>
    <div class="mini-content" id="miniContent"></div>
    <div class="mini-footer">
      <button type="button" class="mini-btn mini-btn-primary" id="miniCheckout" disabled>Checkout</button>
      <button type="button" class="mini-btn mini-btn-ghost" id="miniViewCart" disabled>View cart</button>
    </div>
  </aside>
  <button class="back-fab" data-back data-fallback="{prefix}" aria-label="Go back to previous page">← Back</button>
  <button class="to-top" id="toTop" aria-label="Back to top">↑</button>"""

def page_shell(title, meta_desc, path, prefix, main_html, ld=None, og_image=""):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  {head_html(title, meta_desc, path, prefix, og_image, ld)}
</head>
<body data-root-prefix="{prefix}">
  {header_html(prefix)}
  <main id="main">
{main_html}
  </main>
  {footer_html(prefix)}
  <script src="{prefix}assets/js/main.js" defer></script>
</body>
</html>
"""

def breadcrumb_html(trail, prefix):
    parts = [f'<a href="{prefix}">Home</a>']
    for label, p in trail:
        parts.append('<span class="sep" aria-hidden="true">›</span>')
        if p is None:
            parts.append(f'<span aria-current="page">{esc(label)}</span>')
        else:
            parts.append(f'<a href="{prefix}{p}/">{esc(label)}</a>')
    return '<nav class="breadcrumb" aria-label="Breadcrumb">' + "".join(parts) + "</nav>"


def hero_breadcrumb_html(trail, prefix):
    return f'<div class="hero-breadcrumb"><div class="container">{breadcrumb_html(trail, prefix)}</div></div>'


def hero_html(trail, prefix, title, image, alt="", description="", fit="cover", tone="", width=1600, height=600):
    tone_attr = f' data-hero-tone="{esc(tone)}"' if tone else ""
    description_html = f'          <p>{esc(description)}</p>\n' if description else ""
    return f"""    {hero_breadcrumb_html(trail, prefix)}
    <section class="cat-hero" data-hero-fit="{fit}"{tone_attr} style="--cat-hero-image: url('{esc(prefix + image)}')">
      <div class="cat-hero-inner">
        <div class="cat-hero-text">
          <h1>{esc(title)}</h1>
{description_html}        </div>
        <div class="cat-hero-media"><img src="{esc(prefix + image)}" alt="{esc(alt or title)}" width="{width}" height="{height}" fetchpriority="high"></div>
      </div>
    </section>"""


def blocks_html(blocks, prefix, skip_first_h1=True, skip_first_img=False):
    out, li_buf = [], []
    def flush_li():
        if li_buf:
            out.append("<ul>" + "".join(f"<li>{esc(x)}</li>" for x in li_buf) + "</ul>")
            li_buf.clear()
    first_h1_skipped = not skip_first_h1
    first_img_skipped = not skip_first_img
    for b in blocks or []:
        t = b["t"]
        if t == "img":
            flush_li()
            if not first_img_skipped:
                first_img_skipped = True
                continue
            src = prefix + b["local"] if b.get("local") else b.get("src", "")
            if src:
                out.append(f'<img src="{esc(src)}" alt="{esc(b.get("alt", ""))}" loading="lazy" decoding="async">')
            continue
        txt = b.get("text", "")
        if t == "h1" and not first_h1_skipped:
            first_h1_skipped = True
            continue
        if t == "li":
            li_buf.append(txt)
            continue
        flush_li()
        tag = "h2" if t == "h1" else t
        if tag == "p":
            out.append(f"<p>{esc(txt)}</p>")
        elif tag in ("h2", "h3", "h4"):
            out.append(f"<{tag}>{esc(txt)}</{tag}>")
        elif tag == "blockquote":
            out.append(f"<blockquote>{esc(txt)}</blockquote>")
    flush_li()
    return "\n".join(out)

def card_html(p, prefix, catalog=False, subpath=None):
    try:
        price_num = "%g" % float(p.get("price"))
    except Exception:
        price_num = "0"
    attrs = f' data-name="{esc(p["name"])}" data-price="{price_num}"'
    if subpath:
        attrs += f' data-sub="{esc(subpath)}"'
    _pct = discount_pct(p["path"].rsplit("/", 1)[-1])
    _badge = f'<span class="card-discount">-{_pct}%</span>' if _pct else ""
    return f"""<article class="card"{attrs}>
              <a href="{prefix}{p['path']}/"><img src="{prefix}{esc(p.get('image',''))}" alt="{esc(p['name'])}" width="600" height="450" loading="lazy" decoding="async">{_badge}</a>
              <h3><a href="{prefix}{p['path']}/">{esc(p['name'])}</a></h3>
              <p class="price">{price_html(p.get('price',''), p.get('price_high',''))}</p>
            </article>"""

# ---------------------------------------------------------------- page builders

def _fmt_int(v):
    try:
        return f"{float(v):,.0f}"
    except Exception:
        return str(v)

def build_deals(cat, prod_by_path, cat_by_path, page_paths):
    """Creative sale landing for /asghar-deal/ built from the real
    discount data (data/discounts.json, sourced from the official API)."""
    path, prefix = cat["path"], prefix_for(cat["path"])
    by_slug = {}
    for p in prod_by_path.values():
        by_slug.setdefault(p.get("slug") or p["path"].rsplit("/", 1)[-1], p)

    seating = {"sofas", "sectional-sofas", "loveseats", "chaise-lounges",
               "accent-arm-chairs", "armchair-deals", "ottomans"}
    bed_segs = {"beds", "beds-in-999", "bed-with-free-mattress", "beds-combo-deals",
                "beds-combo-deal", "bedroom-sets", "kids-bed", "bunk-beds",
                "daybeds", "wall-panel-beds"}
    rows = []
    for slug, d in DISCOUNTS.items():
        p = by_slug.get(slug)
        pct = discount_pct(slug)
        if not p or not pct:
            continue
        try:
            price = float(p.get("price")); compare = float(d["compare"])
        except Exception:
            continue
        segs = p["path"].split("/")
        tags = []
        if pct >= 50:
            tags.append("mega")
        if price <= 999:
            tags.append("under999")
        if any(s in seating for s in segs):
            tags.append("sofas")
        if any(s in bed_segs for s in segs) or "bed" in slug:
            tags.append("beds")
        if segs[0] == "living-room":
            tags.append("living")
        if any("dining" in s for s in segs):
            tags.append("dining")
        if segs[0] == "bed-room":
            tags.append("bedroom")
        if segs[0] == "kids-furniture":
            tags.append("kids")
        rows.append({"p": p, "slug": slug, "pct": pct, "price": price,
                     "compare": compare, "save": compare - price, "tags": tags})
    rows.sort(key=lambda r: (-r["pct"], -r["save"], r["price"]))
    max_pct = rows[0]["pct"] if rows else 0
    top_save_row = max(rows, key=lambda r: r["save"]) if rows else None

    def deal_card(r, rank=0):
        p, pct = r["p"], r["pct"]
        rank_html = f'<span class="deal-rank">#{rank}</span>' if rank else ""
        badge = f'<span class="card-discount">-{pct}%</span>'
        return (f'<article class="card deal-card" data-name="{esc(p["name"])}" '
                f'data-price="{r["price"]:g}" data-pct="{pct}" data-save="{r["save"]:g}" '
                f'data-tags="{esc(" ".join(r["tags"]))}">'
                f'<a href="{prefix}{p["path"]}/"><img src="{prefix}{esc(p.get("image", ""))}" '
                f'alt="{esc(p["name"])}" width="600" height="450" loading="lazy" decoding="async">'
                f'{badge}{rank_html}</a>'
                f'<h3><a href="{prefix}{p["path"]}/">{esc(p["name"])}</a></h3>'
                f'<p class="deal-was"><s>AED {fmt_price(r["compare"])}</s>'
                f'<span class="deal-savepill">Save AED {_fmt_int(r["save"])}</span></p>'
                f'<p class="price">{price_html(p.get("price", ""), p.get("price_high", ""))}</p>'
                f'<a class="deal-shop" href="{prefix}{p["path"]}/">Shop this deal →</a>'
                f'</article>')

    # Premium hero: one calm editorial image (official bedroom banner).
    hero_media = (
        '<figure class="deals-hero-media"><span class="deals-hero-img">'
        f'<img src="{prefix}assets/img/banners/bedroom.webp" alt="Asghar Furniture bedroom collection" width="900" height="910" fetchpriority="high"></span>'
        f'<figcaption class="deals-hero-card"><strong>Up to {max_pct}% off</strong><small>Selected furniture</small></figcaption></figure>')
    ticker_items = [f"UP TO {max_pct}% OFF SELECTED FURNITURE", "BEDS IN 999", "SOFAS IN 1999",
                    "FREE MATTRESS COMBOS"]
    if top_save_row:
        ticker_items.append(f"SAVE AED {_fmt_int(top_save_row['save'])} ON {top_save_row['p']['name'].upper()}")
    ticker_items += ["MADE TO ORDER IN THE UAE", "CUSTOM COLOURS & SIZES", "12 INTEREST-FREE PAYMENTS*"]
    ticker_one = "".join(f"<span>{esc(t)} <i>✦</i></span>" for t in ticker_items)
    ticker = f'<div class="deals-ticker-track">{ticker_one}{ticker_one}</div>'

    def img_for(pred, fallback_slug=""):
        cands = sorted((p for p in prod_by_path.values() if pred(p)), key=lambda p: p["path"])
        if cands:
            return cands[0].get("image", "")
        p = by_slug.get(fallback_slug)
        return p.get("image", "") if p else ""

    def min_price(pred, default=""):
        vals = []
        for p in prod_by_path.values():
            if pred(p):
                try:
                    vals.append(float(p.get("price")))
                except Exception:
                    pass
        return _fmt_int(min(vals)) if vals else default

    def max_pct_for(pred, default=""):
        vals = [r["pct"] for r in rows if pred(r["p"])]
        return str(max(vals)) if vals else default

    tiles = [
        ("beds-in-999/", "Beds in 999",
         "Designer beds that start at just AED 999",
         "FROM AED " + min_price(lambda p: "beds-in-999" in p["path"], "999"),
         img_for(lambda p: p.get("slug") == "knox-velvet-bed", "knox-velvet-bed"), ""),
        ("sofa-in-1999/", "Sofas in 1999",
         "Big comfort, friendly prices — from AED 1,999",
         "FROM AED " + min_price(lambda p: "sofa-in-1999" in p["path"], "1,999"),
         img_for(lambda p: "sofa-in-1999" in p["path"]), ""),
        ("bed-with-free-mattress/", "Free Mattress Beds",
         "10 designer beds with a free mattress",
         "FREE MATTRESS",
         img_for(lambda p: p.get("slug") == "adler-curved-designer-bed-with-free-mattress",
                 "adler-curved-designer-bed-with-free-mattress"), ""),
        ("beds-combo-deals/", "Bed Combo Deals",
         "Complete bed combos, ready to move in",
         "FROM AED " + min_price(lambda p: "beds-combo-deals" in p["path"], "2,299"),
         img_for(lambda p: p.get("slug") == "amul-tufted-bed-combo-deal", "amul-tufted-bed-combo-deal"), ""),
        ("tv-cabinets-deal/", "TV Cabinets Deal",
         "Media walls & consoles on sale now",
         ("UP TO " + max_pct_for(lambda p: "tv-cabinets" in p["path"]) + "% OFF") if max_pct_for(lambda p: "tv-cabinets" in p["path"]) else "ON SALE",
         img_for(lambda p: "tv-cabinets-deal" in p["path"]), ""),
        ("#all-deals", "Under AED 999",
         "Great style, even better value",
         "STEALS",
         img_for(lambda p: p.get("slug") == "demps-upholstered-bench", "demps-upholstered-bench"),
         ' data-goto-filter="under999"'),
    ]
    tiles_html = ""
    for href, title, sub, sticker, img, extra in tiles:
        if not img:
            continue
        tile_href = href if href.startswith("#") else prefix + href
        tiles_html += (f'<a class="deal-tile" href="{tile_href}"{extra}>'
                       f'<img src="{prefix}{esc(img)}" alt="{esc(title)}" loading="lazy" decoding="async">'
                       f'<span class="deal-tile-sticker">{esc(sticker)}</span>'
                       f'<span class="deal-tile-text"><strong>{esc(title)}</strong>'
                       f'<small>{esc(sub)}</small><em>Shop now →</em></span></a>')

    drops_html = "\n".join(deal_card(r, i + 1) for i, r in enumerate(rows[:8]))
    grid_html = "\n".join(deal_card(r) for r in rows)

    filters = [("all", "All deals"), ("mega", "50%+ off"), ("under999", "Under AED 999"),
               ("beds", "Beds"), ("sofas", "Sofas & seating"), ("living", "Living room"),
               ("dining", "Dining"), ("bedroom", "Bedroom"), ("kids", "Kids")]
    filter_btns = "".join(
        f'<button type="button" class="deal-filter{" active" if k == "all" else ""}" data-filter="{k}">{esc(label)}</button>'
        for k, label in filters)

    wall_links = {
        "christmas-sale.webp": "sale-50-off/", "up-to-70.webp": "sale-upto-70-off/",
        "deals-under-999.webp": "beds-in-999/", "free-mattress.webp": "bed-with-free-mattress/",
        "in-store-exclusives.webp": "in-store-exclusives/", "sofa-deals.webp": "sofa-deals/",
        "bed-combo.webp": "beds-combo-deals/", "premium-sofa.webp": "premium-sofa-deals/",
        "999-beds.webp": "beds-in-999/", "kids-furniture.webp": "kids-furniture/",
        "arabic-majlis.webp": "arabic-majlis-collection/", "loyalty-programme.webp": "asghar-rewards/",
    }
    wall_html = ""
    for b in cat.get("blocks", []):
        if b.get("t") != "img" or not b.get("local"):
            continue
        _pos = ' style="object-position:left center"' if b["local"].rsplit("/", 1)[-1] == "christmas-sale.webp" else ""
        img = (f'<img src="{prefix}{esc(b["local"])}" alt="{esc(b.get("alt", ""))}" '
               f'loading="lazy" decoding="async"{_pos}>')
        href = wall_links.get(b["local"].rsplit("/", 1)[-1])
        if href:
            wall_html += f'<a class="deal-wall-item" href="{prefix}{href}">{img}</a>'
        else:
            wall_html += f'<figure class="deal-wall-item">{img}</figure>'

    main = f"""    <section class="deals-hero">
      <div class="container deals-hero-inner">
        <div class="deals-hero-copy">
          {breadcrumb_html([(cat["name"], None)], prefix)}
          <p class="deals-eyebrow">The Furniture Sale</p>
          <h1>Furniture Deals <span class="deals-h1-accent">Dubai</span></h1>
          <p class="deals-hero-sub">{esc(cat.get("meta_description") or "")}</p>
          <div class="hero-cta">
            <a class="btn btn-deal" href="#all-deals">Shop all deals ↓</a>
            <a class="deals-text-link" href="{prefix}beds-in-999/">Beds from AED 999 \u2192</a>
          </div>
          <p class="deals-hero-trust">Made to order in the UAE \u2014 in your colour and size.</p>
        </div>
        {hero_media}
      </div>
    </section>
    <div class="deals-ticker" aria-hidden="true">{ticker}</div>
    <section class="section deals-tiles-sec">
      <div class="container">
        <div class="section-head" style="flex-direction:column;align-items:flex-start;gap:6px">
          <p class="deals-kicker">Start with a steal</p>
          <h2>Shop the sale by promise</h2>
          <p class="section-sub">Famous Asghar offers, all in one place.</p>
        </div>
        <div class="deals-tiles">{tiles_html}</div>
      </div>
    </section>
    <section class="section deals-dark">
      <div class="container">
        <div class="section-head" style="flex-direction:column;align-items:flex-start;gap:6px">
          <p class="deals-kicker">⚡ Leaderboard</p>
          <h2>Biggest drops right now</h2>
          <p class="section-sub">The steepest markdowns across the catalog, ranked by % off.</p>
        </div>
        <div class="rail-wrap">
          <button type="button" class="rail-btn prev" aria-label="Scroll deals left"><svg viewBox="0 0 12 18" width="12" height="18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m8 4-4 5 4 5"/></svg></button>
          <div class="rail">{drops_html}</div>
          <button type="button" class="rail-btn next" aria-label="Scroll deals right"><svg viewBox="0 0 12 18" width="12" height="18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m4 4 4 5-4 5"/></svg></button>
        </div>
      </div>
    </section>
    <section class="section" id="all-deals">
      <div class="container">
        <div class="section-head" style="flex-direction:column;align-items:flex-start;gap:6px">
          <p class="deals-kicker">The playground</p>
          <h2>All the deals</h2>
          <p class="section-sub">Filter by discount, budget or room — every price is the live sale price.</p>
        </div>
        <div class="deal-tools">
          <input type="search" id="dealSearch" placeholder="Search deals… e.g. sectional, mirror, bed" aria-label="Search deals by name">
          <div class="deal-filters" role="group" aria-label="Filter deals">
            {filter_btns}
          </div>
          <label class="deal-sort">Sort by
            <select id="dealSort" aria-label="Sort deals">
              <option value="discount">Biggest discount</option>
              <option value="save">Biggest saving (AED)</option>
              <option value="price-asc">Price: Low to High</option>
              <option value="price-desc">Price: High to Low</option>
              <option value="name">Name: A to Z</option>
            </select>
          </label>
        </div>
        <div class="product-grid" id="dealGrid">
{grid_html}
        </div>
        <p class="deal-empty" id="dealEmpty" hidden>No deals match that filter — try another mood, budget or room.</p>
        <p class="deals-fineprint">* 12 interest-free payments available on orders of AED 600 or more. Prices shown are “From” prices where options apply; every piece is made to order to your chosen size and colour.</p>
      </div>
    </section>
    <section class="deals-perks">
      <div class="container deals-perks-grid">
        <div class="deal-perk"><span class="deal-perk-icon">🛠️</span><div><strong>Made to order</strong><small>Crafted in the UAE since 1977 — your size, fabric &amp; colour.</small></div></div>
        <div class="deal-perk"><span class="deal-perk-icon">💳</span><div><strong>Pay in interest-free instalments</strong><small>12 payments on orders over AED 600.</small></div></div>
        <div class="deal-perk"><span class="deal-perk-icon">💬</span><div><strong>Order on WhatsApp</strong><small>Confirm size, colour &amp; delivery with our team in minutes.</small></div></div>
        <div class="deal-perk"><span class="deal-perk-icon">🚚</span><div><strong>Delivered across the UAE</strong><small>Showroom support in Dubai, Abu Dhabi, Sharjah &amp; Ajman.</small></div></div>
      </div>
    </section>
    <section class="section deals-wall-sec">
      <div class="container">
        <div class="section-head" style="flex-direction:column;align-items:flex-start;gap:6px">
          <p class="deals-kicker">Keep exploring</p>
          <h2>More ways to save</h2>
        </div>
        <div class="deals-wall">{wall_html}</div>
      </div>
    </section>"""

    ld_items = [{"@type": "ListItem", "position": i + 1, "name": r["p"]["name"],
                 "url": f"{BASE}/{r['p']['path']}/"} for i, r in enumerate(rows)]
    ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": cat["name"],
           "url": f"{BASE}/{path}/",
           "mainEntity": {"@type": "ItemList", "numberOfItems": len(rows), "itemListElement": ld_items}}]
    return page_shell(cat["title"] or cat["name"], category_description(cat), path, prefix, main, ld=ld,
                      og_image=f"{BASE}/{cat['banner']}" if cat.get("banner") else "")

def build_category(cat, prod_by_path, cat_by_path, page_paths):
    if cat["path"] == "asghar-deal":
        return build_deals(cat, prod_by_path, cat_by_path, page_paths)
    path, prefix = cat["path"], None
    prefix = prefix_for(path)
    segs = path.split("/")
    trail = []
    if len(segs) > 1 and segs[0] in cat_by_path:
        trail.append((cat_by_path[segs[0]]["name"], segs[0]))
    trail.append((cat["name"], None))
    members = [prod_by_path[m] for m in cat["members"] if m in prod_by_path]
    _wooden_members = set(cat_by_path.get("bed-room/beds/wooden-beds", {}).get("members", []))
    def sub_for(p):
        if path == "bed-room/beds/wooden-beds":
            return path
        if path == "beds" and p["path"] in _wooden_members:
            return "bed-room/beds/wooden-beds"
        if path == "shop-catalog":
            return p["parent_path"]
        sp = subcategory_for(p["path"], path)
        if sp == path and not p["path"].startswith(path + "/"):
            sp = p["parent_path"]
        return sp
    groups = {}
    for p in members:
        sp = sub_for(p)
        if sp not in groups:
            groups[sp] = [humanize(sp.split("/")[-1]), []]
        groups[sp][1].append(p)
    cards = "\n".join(card_html(p, prefix, subpath=sub_for(p)) for p in members)
    hero_image = category_hero(path, cat.get("banner"), members, prod_by_path)
    hero_fit = category_hero_fit(hero_image)
    hero_alt = NEW_ARRIVALS_ALT if path == "new-arrivals" else cat["name"]
    hero_copy = NEW_ARRIVALS_COPY if path == "new-arrivals" else cat.get("meta_description", "")
    hero_width, hero_height = (595, 311) if path == "new-arrivals" else (1600, 600)
    og = f"{BASE}/{hero_image}"
    blocks_section = ""
    if path in PROMO_RENDER_BLOCKS and len(cat.get("blocks", [])) > 2:
        inner = blocks_html(cat["blocks"], prefix)
        if inner.strip():
            blocks_section = f'\n    <div class="article">\n{inner}\n    </div>'
    chips = ""
    if len(groups) > 1:
        chip_btns = ['<button type="button" class="sub-chip active" data-sub="all" aria-pressed="true">All</button>']
        for sp, (label, group_members) in groups.items():
            group_cat = cat_by_path.get(sp, {})
            chip_image = category_hero(sp, group_cat.get("banner"), group_members, prod_by_path)
            chip_fit = category_hero_fit(chip_image)
            chip_btns.append(f'<button type="button" class="sub-chip" data-sub="{esc(sp)}" data-hero-image="{esc(prefix + chip_image)}" data-hero-fit="{chip_fit}" aria-pressed="false">{esc(label)}</button>')
        chips = '<div class="sub-chips" role="group" aria-label="Filter by subcategory">' + "".join(chip_btns) + "</div>"
    search_html = ('<input type="search" id="catalogSearch" placeholder="Search all products by name…" '
                   'aria-label="Search products by name">') if path == "shop-catalog" else ""
    tools = f"""<div class="listing-tools">
        {search_html}
        {chips}
        <label class="sort-label">Sort by
          <select id="sortSelect" aria-label="Sort products">
            <option value="popular">Popular</option>
            <option value="price-asc">Price: Low to High</option>
            <option value="price-desc">Price: High to Low</option>
          </select>
        </label>
      </div>
      """
    grid_id = ' id="productGrid"'
    main = f"""{hero_html(trail, prefix, cat['name'], hero_image, hero_alt, hero_copy, hero_fit,
                          width=hero_width, height=hero_height)}
    <section class="section" style="padding-top:44px">
      <div class="container">
        {tools}
        <div class="product-grid"{grid_id}>
{cards}
        </div>
      </div>
    </section>{blocks_section}"""
    ld_items = [{"@type": "ListItem", "position": i + 1, "name": p["name"],
                 "url": f"{BASE}/{p['path']}/"} for i, p in enumerate(members[:100])]
    ld = [
        {"@context": "https://schema.org", "@type": "CollectionPage", "name": cat["name"],
         "url": f"{BASE}/{path}/",
         "mainEntity": {"@type": "ItemList", "numberOfItems": len(members), "itemListElement": ld_items}},
    ]
    return page_shell(cat["title"] or cat["name"], category_description(cat), path, prefix, main, ld=ld, og_image=og)


def explicit_size_options(path, description, offer_count):
    """Recover only unambiguous two-option sizes from catalog copy and its published range."""
    try:
        if int(offer_count or 0) != 2:
            return []
    except (TypeError, ValueError):
        return []
    text = str(description or "").replace("\\n", "\n")
    segments = set(path.split("/"))
    options = {}
    if "dining-sets" in segments:
        for m in re.finditer(r"\bDining\s+Set\s*:?\s*1\s*\+\s*(\d+)\s*Seater\b", text, re.I):
            n = int(m.group(1)); options[n] = f"Dining Set 1 + {n} Seater"
        for m in re.finditer(r"\bSet\s+Includes\s*:\s*1\s*Table\s*\+\s*(\d+)\s*Chairs?\b", text, re.I):
            n = int(m.group(1)); options[n] = f"Dining Set 1 + {n} Seater"
    if "dining-tables" in segments:
        for m in re.finditer(r"(?im)^\s*(\d+)\s*Seater\s+Table\s*:", text):
            n = int(m.group(1)); options[n] = f"{n} Seater"
    if "wardrobes" in segments:
        for m in re.finditer(r"\b(\d+)\s*[- ]?\s*Doors?\s*:", text, re.I):
            n = int(m.group(1)); options[n] = f"{n} Door"
    if segments & {"sofas", "sectional-sofas"}:
        for m in re.finditer(r"(?im)^\s*(\d+)\s*Seater(?:\s+Sofa)?\s*:", text):
            n = int(m.group(1)); options[n] = f"{n} Seater"
    return [options[n] for n in sorted(options)] if len(options) == 2 else []


def size_sort_hint(label):
    text = str(label or "").lower()
    words = {"single": 1, "one": 1, "two": 2, "double": 2, "three": 3, "four": 4,
             "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
    m = re.search(r"\b(single|one|two|double|three|four|five|six|seven|eight|nine|ten)\s*seater", text)
    if m:
        return words[m.group(1)]
    m = re.search(r"\b(\d+)\s*seater", text)
    if m:
        return int(m.group(1))
    m = re.search(r"\b(\d+)\s*\+\s*(\d+)\b", text)
    if m:
        return int(m.group(2))
    m = re.search(r"\b(small|medium|large)\s*size\b", text)
    if m:
        return {"small": 1, "medium": 2, "large": 3}[m.group(1)]
    m = re.search(r"\bsize\s*(\d+)\b", text)
    if m:
        return int(m.group(1))
    m = re.search(r"\b(\d+(?:\.\d+)?)\s*(?:cm|door)", text)
    if m:
        return float(m.group(1))
    return float("inf")


def build_product(p, prod_by_path, cat_by_path, page_paths, products):
    path, prefix = p["path"], prefix_for(p["path"])
    segs = path.split("/")
    trail = []
    for i in range(1, len(segs)):
        pre = "/".join(segs[:i])
        if pre in cat_by_path:
            trail.append((cat_by_path[pre]["name"], pre))
        elif pre in page_paths:
            trail.append((humanize(segs[i - 1]), pre))
    trail.append((p["name"], None))
    prose, specs, rest_note = parse_description(p["description"])
    gallery = p.get("gallery_images_original") or []
    main_local = p.get("image", "")
    slides = [main_local] if main_local else []
    for u in gallery[1:]:
        loc = GALLERY_MAP.get(u)
        if not loc and u == p.get("main_image_original"):
            loc = main_local
        if loc and loc not in slides:
            slides.append(loc)
    if not slides:
        slides = gallery[:1]
    multi = len(slides) > 1
    thumbs = ""
    if multi:
        parts = []
        for i, s in enumerate(slides):
            act = " active" if i == 0 else ""
            cur = ' aria-current="true"' if i == 0 else ""
            parts.append(f'<button type="button" class="pd-thumb{act}" data-full="{esc(prefix + s)}" aria-label="View photo {i+1}"{cur}><img src="{esc(prefix + s)}" alt="{esc(p["name"])} — photo {i+1}" loading="lazy" decoding="async" width="168" height="128"></button>')
        thumbs = f'<div class="pd-thumbs">{chr(10).join(parts)}</div>'
    try:
        price_num = float(p.get("price"))
    except Exception:
        price_num = 0.0
    try:
        high_num = float(p.get("price_high"))
    except Exception:
        high_num = price_num
    is_range = high_num > price_num
    price_block = f'<p class="pd-price">{price_html(p.get("price", ""), p.get("price_high", ""))}</p>'
    install_html = ""
    _pct = discount_pct(p["slug"])
    discount_html = f'<p class="pd-discount"><s>AED {fmt_price(DISCOUNTS[p["slug"]]["compare"])}</s><span class="pd-save">Save {_pct}%</span></p>' if _pct else ""
    _wooden_members = set(cat_by_path.get("bed-room/beds/wooden-beds", {}).get("members", []))
    wooden_link = f'<p class="pd-wooden"><a href="{prefix}bed-room/beds/wooden-beds/">🪵 Browse all wooden beds \u2192</a></p>' if p["path"] in _wooden_members else ""
    if price_num >= 600:
        install_html = f'<p class="pd-install">or 12 interest-free payments of <strong>AED {fmt_price(round(price_num / 12))}</strong> — Shop now, pay later</p>'
    price_note = ""
    if p.get("offer_count") and int(p["offer_count"]) > 1:
        price_note = f'<p class="pd-price-note">{p["offer_count"]} size / option combinations — final price depends on the size you choose.</p>'
    add_attrs = (f'data-add-to-cart data-slug="{esc(p["slug"])}" data-name="{esc(p["name"])}" '
                 f'data-price="{price_num:g}" data-image="{esc(main_local)}" data-sku="{esc(p.get("sku") or "")}"'
                 + (f' data-compare="{float(DISCOUNTS[p["slug"]]["compare"]):g}"' if p["slug"] in DISCOUNTS else ""))
    price_block += '<p class="pd-vat-note">Inclusive of VAT</p>'
    wa_base = f"Hi Asghar Furniture, I am interested in the {p['name']}"
    if p.get("sku"):
        wa_base += f" (SKU {p['sku']})"
    wa_base += ". Please share price and customization details."
    wa_href = "https://wa.me/971800274427?text=" + urllib.parse.quote(wa_base)
    # Official options/variant prices are category-independent. The bed-only
    # fallback is retained for legacy bed names; other fallbacks require two
    # explicitly described sizes and a matching published price range.
    _var = VARIANTS.get(p["slug"]) or {}
    _bed_segs = {"beds", "beds-in-999", "bed-with-free-mattress", "beds-combo-deals",
                 "beds-combo-deal", "wall-panel-beds", "mattresses", "kids-bed",
                 "bunk-beds", "daybeds", "bedroom-sets"}
    _is_bed_mattress = any(s in _bed_segs for s in path.split("/"))
    colors = []  # (name, from-price)
    if _var.get("colors"):
        colors = [(c["name"], c["price"]) for c in _var["colors"] if c.get("name")]
    else:
        _spec_colors = []
        for k, v in specs:
            if str(k).strip().lower().startswith(("color", "colour")):
                _spec_colors = [c.strip() for c in str(v).split(",") if c.strip()][:14]
                break
        colors = [(c, price_num) for c in _spec_colors]
    sizes = []  # (label, price, compare)
    if _var.get("sizes"):
        sizes = [(s["label"], s["price"], s.get("compare")) for s in _var["sizes"] if s.get("label")]
        def _dim_key(item):
            m = re.search(r"(\d+(?:\.\d+)?)\s*x\s*(\d+(?:\.\d+)?)", item[0], re.I)
            return (float(m.group(1)), float(m.group(2))) if m else (1e9, 0)
        if _is_bed_mattress and sizes and all(re.search(r"\d+\s*x\s*\d+", s[0], re.I) for s in sizes):
            sizes = [s for _, s in sorted(enumerate(sizes), key=lambda t: (_dim_key(t[1]), t[0]))]
        else:
            sizes.sort(key=lambda s: (float(s[1]), size_sort_hint(s[0])))
    elif _is_bed_mattress:
        _BED_SIZE_ORDER = ["Single", "Twin", "Small Double", "Double", "Queen", "King", "Super King"]
        def _parse_sizes_fb(val):
            found = []
            low = str(val).lower()
            for i, nm in enumerate(_BED_SIZE_ORDER):
                if re.search(r"\b" + re.escape(nm.lower()) + r"\b", low):
                    found.append((i, nm))
            return [n for _, n in sorted(found)] if len(found) >= 2 else []
        _parsed = []
        for k, v in specs:
            if "size" in str(k).lower():
                _parsed = _parse_sizes_fb(v)
                if len(_parsed) >= 2:
                    break
        if len(_parsed) < 2:
            for m in re.finditer(r"(?:bed\s*sizes?|sizes?|bed\s*size)\s*:\s*([^\n.;]+)", str(p.get("description") or ""), re.I):
                _parsed = _parse_sizes_fb(m.group(1))
                if len(_parsed) >= 2:
                    break
        for i, nm in enumerate(_parsed):
            if len(_parsed) == 1 or i == 0:
                _pr = price_num
            elif i == len(_parsed) - 1:
                _pr = high_num
            else:
                _pr = round(price_num + (high_num - price_num) * i / (len(_parsed) - 1))
            sizes.append((nm, _pr, None))
    elif _var.get("type") == "variable" and high_num > price_num:
        _parsed = explicit_size_options(path, p.get("description"), p.get("offer_count"))
        if _parsed:
            sizes = [(_parsed[0], price_num, None), (_parsed[1], high_num, None)]
    option_html = ""
    variant_map, compare_map = {}, {}
    combos = _var.get("combos") or {}
    default_size = sizes[0][0] if sizes else ""
    default_color = colors[0][0] if colors else ""
    size_details = {}
    if "dining-sets" in path.split("/") and any(s[0].lower() in {"small size", "large size"} for s in sizes):
        dining_options = explicit_size_options(path, p.get("description"), p.get("offer_count"))
        if len(dining_options) == 2:
            for label, option in zip(("Small Size", "Large Size"), dining_options):
                seats = re.search(r"(\d+)\s*Seater$", option)
                if seats:
                    size_details[label] = f"1 table + {seats.group(1)} seats"
    if sizes:
        _opts = ""
        for _label, _pr, _comp in sizes:
            variant_map[_label + "|"] = _pr
            if _comp:
                compare_map[_label + "|"] = _comp
            _display_price = combos.get(_label + "|" + default_color, _pr) if default_color else _pr
            _detail = f' data-detail="{esc(size_details[_label])}"' if _label in size_details else ""
            _opts += f'<option value="{esc(_label)}" data-price="{_display_price:g}"{_detail}>{esc(_label)} \u2014 AED {_fmt_int(_display_price)}</option>'
        option_html += f'<div class="pd-option-wrap"><label>Size <select id="pdSize" data-opt>{_opts}</select></label></div>'
    if colors:
        _opts = ""
        for _cname, _cprice in colors:
            if not sizes:
                variant_map["|" + _cname] = _cprice
            _display_price = combos.get(default_size + "|" + _cname, _cprice) if default_size else _cprice
            _opts += f'<option value="{esc(_cname)}" data-price="{_display_price:g}">{esc(_cname)} \u2014 AED {_fmt_int(_display_price)}</option>'
        option_html += f'<div class="pd-option-wrap"><label>Color / Finish <select id="pdOption" data-opt>{_opts}</select></label></div>'
    for _k, _pr in combos.items():
        variant_map[_k] = _pr
    arrows = ""
    if multi:
        arrows = ('<button type="button" class="pd-nav pd-prev" aria-label="Previous photo"><svg viewBox="0 0 12 18" width="12" height="18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m8 4-4 5 4 5"/></svg></button>'
                  '<button type="button" class="pd-nav pd-next" aria-label="Next photo"><svg viewBox="0 0 12 18" width="12" height="18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m4 4 4 5-4 5"/></svg></button>')
    gallery_html = f"""<div class="pd-gallery">
            <div class="pd-main pd-stage" id="pdStage" tabindex="0" role="region" aria-label="Product photos">
              <img id="pdMainImg" src="{prefix}{esc(main_local)}" alt="{esc(p['name'])}" width="1000" height="750" fetchpriority="high">
              <span class="pd-badge">Made to Order</span>
              {arrows}
              <button type="button" class="pd-expand" aria-label="View photo fullscreen"><svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/></svg></button>
            </div>
            {thumbs}
          </div>"""
    trust_items = [("truck.svg", "Free Delivery", "within 5–7 working days"),
                   ("uae.svg", "Made in the UAE", "crafted to order"),
                   ("time.svg", "Shop Now, Pay Later", "12 interest-free installments"),
                   ("customer.svg", "500K+", "happy customers")]
    trust_html = '<div class="pd-trust">' + "".join(
        f'<div><img src="{prefix}assets/img/features/{icon}" alt="" width="34" height="34" loading="lazy"><span><strong>{t}</strong>{s}</span></div>'
        for icon, t, s in trust_items) + "</div>"
    share_url = f"{BASE}/{path}/"
    share_text = urllib.parse.quote(f"{p['name']} — Asghar Furniture {share_url}")
    share_html = (f'<div class="pd-share"><span>Share:</span>'
                  f'<a href="https://wa.me/?text={share_text}" target="_blank" rel="noopener">WhatsApp</a>'
                  f'<button type="button" data-copy-link>Copy link</button>'
                  f'<a href="mailto:?subject={urllib.parse.quote(p["name"] + " | Asghar Furniture")}&body={share_text}">Email</a></div>')
    desc_paras = [t.strip() for t in re.split(r"\n\s*\n", prose or "") if t.strip()]
    desc_html = "".join(f"<p>{esc(t)}</p>" for t in desc_paras)
    specs_html = ""
    if specs:
        rows = "\n".join(f"<dt>{esc(k)}</dt><dd>{esc(v)}</dd>" for k, v in specs)
        specs_html = f'<dl class="specs">{rows}</dl>'
        if rest_note:
            specs_html += f'\n        <p>{esc(rest_note)}</p>'
    elif rest_note:
        desc_html += f"<p>{esc(rest_note)}</p>"
    tab_btns = '<button type="button" role="tab" id="pd-tab-desc" aria-controls="pd-panel-desc" class="active" aria-selected="true">Description</button>'
    panels = f'<div class="pd-tab-panel active" role="tabpanel" id="pd-panel-desc" aria-labelledby="pd-tab-desc">{desc_html}</div>'
    if specs:
        tab_btns += '<button type="button" role="tab" id="pd-tab-specs" aria-controls="pd-panel-specs" aria-selected="false" tabindex="-1">Specifications</button>'
        panels += f'<div class="pd-tab-panel" role="tabpanel" id="pd-panel-specs" aria-labelledby="pd-tab-specs">{specs_html}</div>'
    tab_btns += '<button type="button" role="tab" id="pd-tab-delivery" aria-controls="pd-panel-delivery" aria-selected="false" tabindex="-1">Delivery &amp; Payment</button>'
    panels += f"""<div class="pd-tab-panel" role="tabpanel" id="pd-panel-delivery" aria-labelledby="pd-tab-delivery">
          <ul class="pd-delivery">
            <li>Free home delivery anywhere in the UAE within 5–7 working days</li>
            <li>Every piece is made to order in the UAE — choose your size, color and fabric</li>
            <li>Shop now, pay later with up to 12 interest-free installments</li>
            <li>Questions about size or customization? <a href="https://wa.me/971800274427" target="_blank" rel="noopener">Chat with us on WhatsApp</a> or <a href="{prefix}contact/">send an enquiry</a></li>
          </ul>
        </div>"""
    siblings = [q for q in products if q["parent_path"] == p["parent_path"] and q["path"] != path][:4]
    related = ""
    if siblings:
        related = ('\n    <section class="section section-alt related"><div class="container">'
                   '<div class="section-head"><h2>You May Also Like</h2></div>'
                   '<div class="product-grid">' + "\n".join(card_html(q, prefix) for q in siblings) + "</div></div></section>")
    recent_html = (f'<section class="section section-alt" id="recentSection" data-prefix="{prefix}" hidden><div class="container">'
                   '<div class="section-head"><h2>Recently Viewed</h2></div>'
                   '<div class="product-grid" id="recentGrid"></div></div></section>')
    lightbox_html = f"""<div class="pd-lightbox" id="pdLightbox" hidden role="dialog" aria-modal="true" aria-label="Product photo viewer">
      <button type="button" class="pd-lb-btn pd-lb-close" aria-label="Close viewer"><svg viewBox="0 0 16 16" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="m4 4 8 8m0-8-8 8"/></svg></button>
      <button type="button" class="pd-lb-btn pd-lb-prev" aria-label="Previous photo"><svg viewBox="0 0 12 18" width="12" height="18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m8 4-4 5 4 5"/></svg></button>
      <img src="{prefix}{esc(main_local)}" alt="{esc(p['name'])}">
      <button type="button" class="pd-lb-btn pd-lb-next" aria-label="Next photo"><svg viewBox="0 0 12 18" width="12" height="18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m4 4 4 5-4 5"/></svg></button>
      <p class="pd-lb-count"></p>
    </div>"""
    modal_html = f"""<div class="cust-overlay" id="custModal" hidden role="dialog" aria-modal="true" aria-label="Customize this furniture">
      <div class="cust-modal">
        <button type="button" class="cust-close" id="custClose" aria-label="Close customization form"><svg viewBox="0 0 16 16" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="m4 4 8 8m0-8-8 8"/></svg></button>
        <div class="cust-body">
          <h2>Want to customize your furniture?</h2>
          <p class="cust-sub">Fill out the form, and we'll get back to you shortly.</p>
          <form class="cust-form" id="custForm" action="{prefix}api/forms/customization" method="post" enctype="multipart/form-data" data-product-name="{esc(p['name'])}" data-product-sku="{esc(p.get('sku') or '')}">
            <input type="hidden" name="productName" value="{esc(p['name'])}"><input type="hidden" name="productSku" value="{esc(p.get('sku') or '')}"><input type="hidden" name="website" value="" tabindex="-1" aria-hidden="true">
            <div class="cust-row">
              <input required type="text" name="fullName" placeholder="Full Name" aria-label="Full Name" autocomplete="name" maxlength="100">
              <div class="cust-phone-wrap"><span class="cust-phone-prefix">+971</span><input required type="tel" name="phone" placeholder="Phone number" aria-label="Phone number" autocomplete="tel" inputmode="tel" maxlength="20"></div>
            </div>
            <input required type="email" name="email" placeholder="Email" aria-label="Email" autocomplete="email" maxlength="254">
            <textarea required name="details" rows="5" placeholder="Please describe the customization details" aria-label="Please describe the customization details" maxlength="3000"></textarea>
            <label class="cust-file-label"><span>Please attach a reference image (if any; JPG, PNG, WebP or GIF, up to 5 MB):</span>
              <div class="cust-file-row"><button type="button" class="cust-file-btn" id="custFileBtn">Choose File</button><span class="cust-file-name" id="custFileName">No file chosen</span></div>
              <input class="cust-file-input" type="file" name="file" id="custFileInput" accept="image/jpeg,image/png,image/webp,image/gif" aria-label="Attach a reference image" tabindex="-1">
            </label>
            <p class="cust-error" id="custError" role="status" aria-live="polite" hidden></p>
            <p class="sandbox-notice" data-sandbox-notice hidden>Sandbox preview: customization requests are disabled and are not sent.</p>
            <button type="submit" class="cust-submit" id="custSubmit">SEND</button>
          </form>
        </div>
      </div>
    </div>"""
    bar_html = f"""<div class="pd-bar" id="pdStickyBar" data-pdpbar="1">
      <button type="button" class="pd-mob-add" {add_attrs} aria-label="Add to cart">ADD TO CART</button>
    </div>"""
    main = f"""    <section class="section pd-page" style="padding-top:36px" data-slug="{esc(p['slug'])}" data-path="{path}" data-name="{esc(p['name'])}" data-image="{esc(main_local)}" data-price="{price_num:g}" data-price-high="{high_num:g}" data-prefix="{prefix}" data-variant-map="{esc(json.dumps(variant_map, ensure_ascii=False))}" data-compare-map="{esc(json.dumps(compare_map, ensure_ascii=False))}">
      <div class="container">
        {breadcrumb_html(trail, prefix)}
        <div class="product-layout">
          {gallery_html}
          <div class="pd-info">
            <h1>{esc(p['name'])}</h1>
            {f'<p class="pd-sku">SKU: {esc(p["sku"])}' if p.get("sku") else ""}
            {f' · <a href="{prefix}{p["parent_path"]}/">{esc(p.get("category_label") or humanize(segs[-2]))}</a></p>' if p.get("sku") else f'<p class="pd-sku"><a href="{prefix}{p["parent_path"]}/">{esc(p.get("category_label") or humanize(segs[-2]))}</a></p>'}
            <div class="pd-buybox" id="pdBuyBox">
              {price_block}
              {install_html}
              {discount_html}
              {price_note}
              {wooden_link}
              <ul class="pd-points">
                <li>Made to order in the UAE — customized to your size, color and fabric</li>
                <li>Free delivery within 5–7 working days</li>
                <li>Shop now, pay later (up to 12 interest-free installments)</li>
              </ul>
              {option_html}
              <div class="pd-buyrow">
                <div class="pd-qty"><button type="button" id="pdQtyMinus" aria-label="Decrease quantity"><svg viewBox="0 0 16 16" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M4 8h8"/></svg></button><input id="pdQty" type="number" min="1" max="10" value="1" aria-label="Quantity"><button type="button" id="pdQtyPlus" aria-label="Increase quantity"><svg viewBox="0 0 16 16" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M4 8h8M8 4v8"/></svg></button></div>
                <button type="button" class="pd-btn-add" {add_attrs}>ADD TO CART</button>
              </div>
              <div class="pd-two-btns">
                <button type="button" class="pd-btn-cust" id="custOpen">CUSTOMIZATION</button>
                <button type="button" class="pd-btn-buy" data-buy-now {add_attrs}>BUY NOW</button>
              </div>
            </div>
            {trust_html}
            {share_html}
          </div>
        </div>
        <div class="pd-tabs" id="pdTabs">
          <div class="pd-tablist" role="tablist" aria-label="Product details">{tab_btns}</div>
          {panels}
        </div>
      </div>
      {recent_html}
      {lightbox_html}
      {modal_html}
      {bar_html}
    </section>{related}"""
    offers = {"@type": "Offer", "url": f"{BASE}/{path}/", "priceCurrency": "AED",
              "availability": "https://schema.org/PreOrder", "itemCondition": "https://schema.org/NewCondition"}
    if str(p.get("price_high")) and str(p.get("price_high")) != str(p.get("price")):
        offers.update({"@type": "AggregateOffer", "lowPrice": str(p["price"]), "highPrice": str(p["price_high"]),
                       "offerCount": p.get("offer_count", 1)})
        offers.pop("price", None)
    else:
        offers["price"] = str(p.get("price", ""))
    ld_images = [f"{BASE}/{s}" for s in slides if not str(s).startswith("http")] or gallery
    ld = {"@context": "https://schema.org", "@type": "Product", "name": p["name"],
          "sku": p.get("sku", ""), "image": ld_images,
          "description": (p.get("description") or "")[:2000],
          "url": f"{BASE}/{path}/", "category": p.get("category_label", ""),
          "brand": {"@type": "Brand", "name": "Asghar Furniture"}, "offers": offers}
    og = f"{BASE}/{main_local}" if main_local else ""
    return page_shell(p.get("title") or p["name"], (prose or p["name"])[:300], path, prefix, main, ld=[ld], og_image=og)

def build_blog_post(post, posts):
    path, prefix = post["path"], prefix_for(post["path"])
    hero = prefix + post["hero_image"] if post.get("hero_image") else ""
    inner = blocks_html(post["blocks"], prefix, skip_first_img=True)
    idx = posts.index(post)
    related_posts = [posts[(idx + 1) % len(posts)], posts[(idx + 2) % len(posts)]]
    cards = "\n".join(
        f"""<article class="blog-card"><a href="{prefix}{r['path']}/"><img src="{prefix}{esc(r.get('hero_image',''))}" alt="{esc(r['title'])}" width="700" height="450" loading="lazy" decoding="async"></a><h3><a href="{prefix}{r['path']}/">{esc(r['title'])}</a></h3></article>"""
        for r in related_posts)
    main = f"""    <section class="page-head"><div class="container">
        {breadcrumb_html([("Blog", "blog"), (post["title"][:60], None)], prefix)}
        <div class="article">
          <h1 style="font-size:clamp(1.9rem,4vw,2.8rem)">{esc(post['title'])}</h1>
          {f'<img src="{esc(hero)}" alt="{esc(post["title"])}" width="1200" height="675" fetchpriority="high" style="border-radius:14px;margin:24px 0">'
            if hero else ""}
{inner}
          <div class="related"><div class="section-head"><h2>More Stories</h2><a class="view-all" href="{prefix}blog/">All articles →</a></div>
          <div class="blog-grid" style="grid-template-columns:repeat(2,1fr)">{cards}</div></div>
        </div>
      </div></section>"""
    og = f"{BASE}/{post['hero_image']}" if post.get("hero_image") else ""
    return page_shell(post["title"], post["meta_description"], path, prefix, main, og_image=og)

def build_blog_index(blog):
    prefix = prefix_for("blog")
    posts = blog["posts"]
    cards = "\n".join(
        f"""<article class="blog-card"><a href="{prefix}{r['path']}/"><img src="{prefix}{esc(r.get('hero_image',''))}" alt="{esc(r['title'])}" width="700" height="450" loading="lazy" decoding="async"></a><h3><a href="{prefix}{r['path']}/">{esc(r['title'])}</a></h3></article>"""
        for r in posts)
    banner = blog["index"].get("banner", "")
    main = f"""    <section class="page-head"><div class="container">
        {breadcrumb_html([("Blog", None)], prefix)}
        <h1>Our Stories</h1>
        <p class="lede">Discover latest updates and insights from Asghar Furniture.</p>
        {f'<img src="{prefix}{esc(banner)}" alt="Our Stories – Asghar Furniture" width="1600" height="600" style="border-radius:14px;margin-top:24px" fetchpriority="high">' if banner else ""}
      </div></section>
    <section class="section" style="padding-top:20px"><div class="container">
      <p class="count-label">{len(posts)} articles</p>
      <div class="blog-grid">{cards}</div>
    </div></section>"""
    return page_shell(blog["index"].get("title") or "Blog | Asghar Furniture",
                      blog["index"].get("meta_description", ""), "blog", prefix, main,
                      og_image=f"{BASE}/{banner}" if banner else "")

def _img(b, prefix, cls=""):
    if not b.get("local"):
        return ""
    return f'<img class="{cls}" src="{prefix}{esc(b["local"])}" alt="{esc(b.get("alt", ""))}" width="{b.get("w", 0)}" height="{b.get("h", 0)}" loading="lazy" decoding="async">'

def internal_href(href, prefix):
    if href.startswith(BASE + "/"):
        url = urllib.parse.urlsplit(href)
        fragment = url.fragment
        if url.path.startswith("/furniture-packages/room/") and not fragment:
            tier = urllib.parse.parse_qs(url.query).get("tier", [""])[0]
            if tier in ("signature", "luxury"):
                fragment = tier
        return prefix + url.path.lstrip("/") + (("?" + url.query) if url.query else "") + (("#" + fragment) if fragment else "")
    if href.startswith("/") and not href.startswith("//"):
        return prefix + href.lstrip("/")
    return href

def _cta_html(b, prefix):
    text = b.get("text", "")
    href = b.get("href", "") or ""
    if text.strip().upper().startswith("ENQUIRE"):
        return f'<a class="btn btn-gold" href="#enquiry-form">{esc(text)}</a>'
    if href.startswith("http") and not href.startswith(BASE + "/"):
        return f'<a class="btn btn-dark" href="{esc(href)}" target="_blank" rel="noopener">{esc(text)}</a>'
    if href:
        return f'<a class="btn btn-dark" href="{esc(internal_href(href, prefix))}">{esc(text)}</a>'
    return f'<span class="btn btn-dark">{esc(text)}</span>'

def _form_html_v2(spec, form_id, prefix=""):
    spec = spec or {}
    parts = [f'<form class="enquiry-form" id="{form_id}" action="{prefix}api/forms/enquiry" method="post">',
             '<input type="hidden" name="website" value="" tabindex="-1" aria-hidden="true">']
    for f in spec.get("fields", []):
        ph = f.get("placeholder") or f.get("name") or "Message"
        low = ph.lower()
        nm = re.sub(r"[^a-z0-9_-]+", "-", (f.get("name") or "").lower()).strip("-")
        if not nm:
            if "name" in low: nm = "name"
            elif "email" in low: nm = "email"
            elif "telephone" in low or "phone" in low or "+971" in low: nm = "phone"
            elif "subject" in low: nm = "subject"
            elif "location" in low or "emirate" in low: nm = "location"
            else: nm = "message"
        typ = f.get("type") or "text"
        if nm == "email": typ = "email"
        elif nm == "phone": typ = "tel"
        elif typ not in ("text", "email", "tel"): typ = "text"
        required = nm in ("name", "email", "location") or (nm == "phone" and form_id == "enquiry-form") or (nm == "message" and ("question" in low or "tell us" in low))
        attrs = f' name="{esc(nm)}" aria-label="{esc(ph)}"' + (' required' if required else '')
        if f.get("tag") == "select":
            options = '<option value="">' + esc(ph) + '</option>' + ''.join(f'<option value="{esc(city)}">{esc(city)}</option>' for city in ("Dubai", "Abu Dhabi", "Sharjah", "Ajman", "Ras Al Khaimah", "Fujairah", "Umm Al Quwain"))
            parts.append(f'<select{attrs}>{options}</select>')
        elif f.get("tag") == "textarea" or nm == "message":
            parts.append(f'<textarea{attrs} placeholder="{esc(ph)}" rows="4" maxlength="3000"></textarea>')
        else:
            autocomplete = {"name": "name", "email": "email", "phone": "tel"}.get(nm, "off")
            maximum = {"name": 100, "email": 254, "phone": 30, "subject": 150}.get(nm, 150)
            attrs += f' autocomplete="{autocomplete}" maxlength="{maximum}"'
            if nm == "phone": attrs += ' inputmode="tel"'
            parts.append(f'<input type="{typ}"{attrs} placeholder="{esc(ph)}">')
    parts.append(f'<button class="btn btn-gold" type="submit">{esc(spec.get("submit") or "SEND")}</button>')
    parts.append("</form>")
    parts.append('<p class="sandbox-notice" data-sandbox-notice hidden>Sandbox preview: enquiries are disabled and are not sent.</p>')
    parts.append('<p class="form-success" id="formSuccess" role="status" aria-live="polite" hidden></p>')
    return "\n".join(parts)

def _blocks_html(blocks, prefix, skip_h1=True, form_spec=None, form_id="contact-form"):
    out, li = [], []
    def flush():
        if li:
            out.append("<ul>" + "".join(f"<li>{policy_text(x)}</li>" for x in li) + "</ul>")
            li.clear()
    for b in blocks or []:
        t = b["t"]
        if t == "h1" and skip_h1:
            continue
        if t == "li":
            li.append(b.get("text", "")); continue
        flush()
        if t == "img":
            cls = "img-icon" if (b.get("w") or 9999) <= 320 else "img-content"
            out.append(_img(b, prefix, cls))
        elif t == "details":
            out.append(f'<details class="acc-item"><summary>{esc(b.get("q", ""))}</summary><div class="acc-a">{esc(b.get("a", ""))}</div></details>')
        elif t == "cta":
            out.append(f'<p class="cta-row">{_cta_html(b, prefix)}</p>')
        elif t == "form":
            out.append(_form_html_v2(form_spec or {"fields": b.get("fields", []), "submit": b.get("submit", "Submit")}, form_id, prefix))
        elif t == "video":
            src = b.get("src", "")
            if src.startswith("https://www.youtube.com/embed/"):
                src = src.replace("https://www.youtube.com/embed/", "https://www.youtube-nocookie.com/embed/", 1)
            src = re.sub(r"([?&])autoplay=1", r"\1autoplay=0", src)
            title = b.get("title") or "Asghar Furniture video"
            out.append(f'<div class="video-wrap"><button type="button" class="video-load" data-video-src="{esc(src)}" aria-label="Play {esc(title)}">Play video</button><iframe title="{esc(title)}" loading="lazy" allow="autoplay; encrypted-media; picture-in-picture" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen hidden></iframe><noscript><a href="{esc(src)}" target="_blank" rel="noopener noreferrer">Watch {esc(title)}</a></noscript></div>')
        elif t in ("h2", "h3", "h4"):
            out.append(f"<{t}>{esc(b.get('text', ''))}</{t}>")
        elif t == "p":
            out.append(f"<p>{policy_text(b.get('text', ''))}</p>")
    flush()
    return "\n".join(out)

def _cards_from_blocks(blocks):
    title, cards, cur = [], [], None
    for b in blocks or []:
        t = b["t"]
        if t == "h2" and cur is None and not cards:
            title.append(b); continue
        if t == "img" and cur and cur.get("heading"):
            cur = None
        if t in ("h3", "h4") and cur and cur.get("heading"):
            cur = None
        if cur is None:
            cur = {"imgs": [], "heading": "", "texts": []}
            cards.append(cur)
        if t == "img":
            cur["imgs"].append(b)
        elif t in ("h3", "h4") and not cur["heading"]:
            cur["heading"] = b.get("text", "")
        elif t == "h2" and not cur["heading"]:
            cur["heading"] = b.get("text", "")
        elif t in ("p", "li"):
            cur["texts"].append(b)
    return title, cards

def _render_section(sec, page, prefix, form_spec, form_id):
    cls = sec.get("cls", "")
    blocks = sec.get("blocks", [])
    if "hero" in cls:
        return ""
    if "quick-actions" in cls:
        items = []
        for b in blocks:
            if b["t"] != "actioncard":
                continue
            items.append(
                f'<a class="action-card" href="{esc(b.get("href", ""))}">'
                f'<img class="ac-icon" src="{prefix}{esc(b.get("icon_local", ""))}" alt="" width="104" height="104">'
                f'<span class="ac-copy"><strong>{esc(b.get("title", ""))}</strong><small>{esc(b.get("text", ""))}</small></span>'
                f'<img class="ac-arrow" src="{prefix}{esc(b.get("arrow_local", ""))}" alt="" width="24" height="24"></a>')
        return f'<section class="doc-section" style="padding-top:0"><div class="container"><div class="action-cards">{"".join(items)}</div></div></section>'
    if "showrooms" in cls:
        thumbs, rest = "", []
        for b in blocks:
            if b["t"] == "branchthumbs":
                figs = "".join(
                    f'<figure><img src="{prefix}{esc(it.get("local", ""))}" alt="{esc(it.get("label", ""))}" loading="lazy" decoding="async"><figcaption>{esc(it.get("label", ""))}</figcaption></figure>'
                    for it in b["items"] if it.get("local"))
                thumbs = f'<div class="branch-thumbs">{figs}</div>'
            else:
                rest.append(b)
        if thumbs:
            rest = [b for b in rest if b["t"] != "cta"]
        return f'<section class="doc-section"><div class="container">{thumbs}<div class="article">{_blocks_html(rest, prefix, form_spec=form_spec, form_id=form_id)}</div></div></section>'
    if "packages" in cls or "rooms" in cls:
        cards = []
        cur = None
        for b in blocks:
            if b["t"] == "img":
                cur = {"imgs": [b], "heading": "", "texts": [], "ctas": []}
                cards.append(cur)
                continue
            if cur is None:
                continue
            if b["t"] in ("h3", "h4") and not cur["heading"]:
                cur["heading"] = b.get("text", "")
            elif b["t"] == "p":
                cur["texts"].append(b)
            elif b["t"] == "cta":
                cur["ctas"].append(b)
        cards_html = []
        for c in cards:
            imgs = "".join(_img(im, prefix, "") for im in c["imgs"])
            htxt = f"<h3>{esc(c['heading'])}</h3>" if c["heading"] else ""
            texts = "".join(f"<p>{esc(x.get('text', ''))}</p>" for x in c["texts"])
            ctas = "".join(_cta_html(x, prefix) for x in c["ctas"])
            cta_row = f'<p class="cta-row">{ctas}</p>' if ctas else ""
            cards_html.append(f'<article class="pkg-card">{imgs}{htxt}{texts}{cta_row}</article>')
        return f'<section class="doc-section"><div class="container"><div class="pkg-grid">{"".join(cards_html)}</div></div></section>'
    if "product-rail" in cls:
        out = []
        for b in blocks:
            if b["t"] != "rail":
                continue
            cards = "".join(card_html(it, prefix) for it in b.get("items", []))
            href = b.get("href", "")
            href = (prefix + href.lstrip("/")) if href and not href.startswith("http") else href
            out.append(f'<section class="doc-section" style="padding-top:10px"><div class="container"><div class="section-head"><h2>{esc(b.get("title", ""))}</h2><a class="view-all" href="{esc(href)}">View All \u2192</a></div><div class="product-grid">{cards}</div></div></section>')
        return "\n".join(out)
    if "bannerlink" in cls:
        out = []
        for b in blocks:
            if b["t"] != "bannerlink":
                continue
            href = b.get("href", "")
            href = (prefix + href.lstrip("/")) if href and not href.startswith("http") else href
            out.append(f'<section class="doc-section" style="padding-top:6px;padding-bottom:6px"><div class="container"><a class="rail-banner" href="{esc(href)}" aria-label="{esc(b.get("title", ""))}"><img src="{prefix}{esc(b.get("img", ""))}" alt="{esc(b.get("alt", ""))}" loading="lazy" decoding="async"><span class="rail-banner-text"><strong>{esc(b.get("title", ""))}</strong><small>VIEW ALL</small></span></a></div></section>')
        return "\n".join(out)
    if "portfolio" in cls or "awards" in cls:
        heads = [b for b in blocks if b["t"] in ("h2", "p")]
        imgs = [b for b in blocks if b["t"] == "img"]
        head_html = "".join(f"<h2>{esc(b.get('text', ''))}</h2>" if b["t"] == "h2" else f"<p>{esc(b.get('text', ''))}</p>" for b in heads)
        gal = "".join(_img(im, prefix, "") for im in imgs)
        gcls = "gallery-grid awards" if "awards" in cls else "gallery-grid"
        return f'<section class="doc-section"><div class="container"><div class="center">{head_html}</div><div class="{gcls}">{gal}</div></div></section>'
    if "split" in cls or "standout" in cls:
        media = [b for b in blocks if b["t"] == "img"]
        text = [b for b in blocks if b["t"] != "img"]
        media_html = f'<div class="split-media{" media-grid" if len(media) > 1 else ""}">' + "".join(_img(m, prefix, "") for m in media) + "</div>"
        text_html = f'<div class="split-text">{_blocks_html(text, prefix, form_spec=form_spec, form_id=form_id)}</div>'
        order = media_html + text_html if blocks and blocks[0]["t"] == "img" else text_html + media_html
        return f'<section class="doc-section"><div class="container"><div class="split-section">{order}</div></div></section>'
    if "usps" in cls or "mvv" in cls or "panels" in cls or "services" in cls or "__blocks" in cls:
        title, cards = _cards_from_blocks(blocks)
        title_html = "".join(f"<h2>{esc(b.get('text', ''))}</h2>" for b in title)
        cards_html = []
        for c in cards:
            imgs = "".join(_img(im, prefix, "") for im in c["imgs"])
            texts = "".join(f"<p>{esc(x.get('text', ''))}</p>" for x in c["texts"])
            htxt = f"<h3>{esc(c['heading'])}</h3>" if c["heading"] else ""
            cards_html.append(f'<div class="fcard">{imgs}{htxt}{texts}</div>')
        return f'<section class="doc-section"><div class="container">{title_html}<div class="feature-cards">{"".join(cards_html)}</div></div></section>'
    if "intro" in cls:
        inner = _blocks_html(blocks, prefix, form_spec=form_spec, form_id=form_id)
        return f'<section class="doc-section" style="padding-top:28px"><div class="container"><div class="center article">{inner}</div></div></section>'
    if "info-strip" in cls:
        texts = "".join(f"<p>{policy_text(b.get('text', ''))}</p>" for b in blocks if b["t"] == "p")
        imgs = "".join(_img(b, prefix, "") for b in blocks if b["t"] == "img")
        return f'<section class="doc-section" style="padding-top:0"><div class="container"><div class="center">{texts}<div class="icon-row">{imgs}</div></div></div></section>'
    if "form" in cls.lower():
        inner = _blocks_html(blocks, prefix, skip_h1=False, form_spec=form_spec, form_id=form_id)
        return f'<section class="doc-section"><div class="container"><div class="form-section-wrap"><div class="article">{inner}</div></div></div></section>'
    if not blocks:
        return ""
    inner = _blocks_html(blocks, prefix, form_spec=form_spec, form_id=form_id)
    return f'<section class="doc-section"><div class="container"><div class="article">{inner}</div></div></section>'

PACKAGE_ROOMS = {"studio": "Studio Packages", "1-bedroom": "1 Bedroom Packages", "2-bedroom": "2 Bedroom Packages"}

def package_cards(page):
    cards, current = [], None
    for section in page.get("sections", []):
        for block in section.get("blocks", []):
            if block.get("t") == "img":
                current = {"image": block, "title": "", "text": "", "ctas": []}
                cards.append(current)
            elif current is not None and block.get("t") in ("h3", "h4") and not current["title"]:
                current["title"] = block.get("text", "")
            elif current is not None and block.get("t") == "p":
                current["text"] = block.get("text", "")
            elif current is not None and block.get("t") == "cta":
                current["ctas"].append(block)
    return cards

def build_package_room(room, pages):
    path = "furniture-packages/room/" + room
    prefix = prefix_for(path)
    title = PACKAGE_ROOMS[room]
    cards = []
    for tier in ("signature", "luxury"):
        page = next((p for p in pages if p.get("path") == "furniture-packages/" + tier), {})
        card = next((c for c in package_cards(page) if c["title"] == title), None)
        if not card:
            continue
        image = _img(card["image"], prefix, "")
        ctas = "".join(_cta_html(b, prefix) for b in card["ctas"] if b.get("text", "").strip().lower() != "explore")
        cards.append(f'<article class="pkg-card" id="{tier}">{image}<h2>{esc(page["name"])}</h2><p>{esc(card["text"])}</p><p class="cta-row">{ctas}<a class="btn btn-gold" href="{prefix}contact/#contact-form">Enquire about this package</a></p></article>')
    main = f'''<section class="page-head"><div class="container">{breadcrumb_html([("Furniture Packages", "furniture-packages"), (title, None)], prefix)}<h1>{esc(title)}</h1><p class="lede">Explore the available Signature and Luxury options for your space.</p></div></section><section class="doc-section"><div class="container"><div class="pkg-grid">{"".join(cards)}</div></div></section>'''
    return page_shell(title + " | Asghar Furniture", "Explore " + title.lower() + " from Asghar Furniture in the UAE.", path, prefix, main)

def build_majlis_packages(pages, categories, products):
    path = "furniture-packages/majlis"
    prefix = prefix_for(path)
    parent = next((p for p in pages if p.get("path") == "furniture-packages"), {})
    card = next((c for c in package_cards(parent) if c["title"] == "Majlis Packages"), {})
    category = next((c for c in categories if c.get("path") == "arabic-majlis-collection"), {})
    products_by_path = {p["path"]: p for p in products}
    members = [products_by_path[p] for p in category.get("members", []) if p in products_by_path][:4]
    image = _img(card["image"], prefix, "") if card.get("image") else ""
    ctas = "".join(_cta_html(b, prefix) for b in card.get("ctas", []) if b.get("text", "").strip().lower() != "explore")
    grid = "".join(card_html(p, prefix) for p in members)
    main = f'''<section class="page-head"><div class="container">{breadcrumb_html([("Furniture Packages", "furniture-packages"), ("Majlis Packages", None)], prefix)}<h1>Majlis Packages</h1><p class="lede">{esc(card.get("text", ""))}</p></div></section><section class="doc-section"><div class="container"><div class="split-section"><div class="split-media">{image}</div><div class="split-text"><h2>Explore Majlis furniture</h2><p>{esc(card.get("text", ""))}</p><p class="cta-row">{ctas}<a class="btn btn-gold" href="{prefix}arabic-majlis-collection/">Browse the Majlis collection</a></p></div></div></div></section><section class="section"><div class="container"><div class="product-grid">{grid}</div></div></section>'''
    return page_shell("Majlis Packages | Asghar Furniture", card.get("text", "Explore Majlis furniture at Asghar Furniture."), path, prefix, main)

def build_static(page, enquiry_form_spec=None):
    path, prefix = page["path"], prefix_for(page["path"])
    form_spec = page.get("form") or enquiry_form_spec
    form_id = "contact-form" if path in ("contact", "shipping") else "enquiry-form"
    hero = dict(page.get("hero") or {})
    trail = [(page["name"], None)]
    if path == "new-arrival":
        hero = {"local": NEW_ARRIVALS_HERO, "alt": NEW_ARRIVALS_ALT, "w": 595, "h": 311}
    elif path == "shipping":
        hero = {"local": SHIPPING_HERO, "alt": SHIPPING_ALT, "w": 700, "h": 413}
    if hero.get("local"):
        fit = "contain" if path in ("contact", "awards") else "cover"
        tone = {"contact": "navy", "awards": "dark"}.get(path, "")
        copy = {"new-arrival": NEW_ARRIVALS_COPY, "shipping": SHIPPING_COPY}.get(path, "")
        head = hero_html(trail, prefix, page["name"], hero["local"], hero.get("alt", ""),
                         copy, fit, tone, hero.get("w") or 1600, hero.get("h") or 600)
    else:
        head = f"""    {hero_breadcrumb_html(trail, prefix)}
    <section class="page-head page-head-simple"><div class="container">
        <h1>{esc(page["name"])}</h1>
        {f'<p class="lede">{esc(page["meta_description"])}</p>' if page.get("meta_description") else ""}
      </div></section>"""
    parts = []
    for sec in page.get("sections", []):
        parts.append(_render_section(sec, page, prefix, form_spec, form_id))
    if path.startswith("enquiry/") and form_spec:
        parts.append(f'<section class="doc-section"><div class="container"><div class="form-section-wrap"><h2>Enquire Now</h2>{_form_html_v2(form_spec, "enquiry-form", prefix)}</div></div></section>')
    if not parts:
        parts.append(f'<section class="page-main"><div class="container"><div class="article">{_blocks_html(page.get("blocks", []), prefix, form_spec=form_spec, form_id=form_id)}</div></div></section>')
    main = head + "\n" + "\n".join(p for p in parts if p)
    return page_shell(page["title"] or page["name"], page["meta_description"], path, prefix, main)

def search_index(products):
    def number(v):
        try:
            return float(v)
        except (TypeError, ValueError):
            return 0
    return [{"s": p["slug"], "p": p["path"], "n": p["name"], "pr": number(p.get("price")),
             "ph": number(p.get("price_high")), "i": p.get("image", "")} for p in products]

def build_utility(path, label, text, products=None, categories=None):
    prefix = prefix_for(path)
    products = products or []
    if path == "search":
        _idx_json = json.dumps(search_index(products), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
        body = f"""<form class="search-page-form" id="searchForm" method="get" action="{prefix}search/" role="search">
          <input type="search" name="q" id="searchPageInput" placeholder="Search products…" aria-label="Search products" maxlength="100">
          <button class="btn btn-gold" type="submit">Search</button></form>
        <div class="search-tools"><label>Sort products <select id="searchSort" aria-label="Sort products">
          <option value="default">Default sorting</option>
          <option value="price-asc">Price: low to high</option>
          <option value="price-desc">Price: high to low</option>
          <option value="popular">Popularity</option></select></label>
          <p class="search-count" id="searchCount"></p></div>
        <div class="product-grid" id="searchResults"></div>
        <p id="searchEmpty" role="status" aria-live="polite" hidden>No products found. Try a different search.</p>
        <noscript><p>JavaScript is needed for search results. <a href="{prefix}shop-catalog/">Browse the catalog</a>.</p></noscript>
        <script type="application/json" id="afSearchIndex">{_idx_json}</script>"""
        main = f"""    <section class="section"><div class="container">
      {breadcrumb_html([("Search", None)], prefix)}
      <div class="placeholder-card"><h1>Search</h1>{body}</div>
    </div></section>"""
        return page_shell("Search | Asghar Furniture", text, path, prefix, main)
    if path == "cart":
        _by_slug = {p["slug"]: p for p in products}
        _deal_cat = next((c for c in (categories or []) if c["path"] == "deal-of-the-week"), None)
        _deal_items = [_by_slug[s] for s in (_deal_cat.get("members", []) if _deal_cat else []) if s in _by_slug][:8]
        if len(_deal_items) < 8:
            for _p in products:
                if _p in _deal_items:
                    continue
                if _p["slug"] in DISCOUNTS:
                    _deal_items.append(_p)
                if len(_deal_items) >= 8:
                    break
        _cards = "".join(card_html(q, prefix) for q in _deal_items)
        body = f"""<div class="cart-grid">
          <div class="cart-bag">
            <h1 class="cart-block-title">MY SHOPPING BAG</h1>
            <div class="cart-empty" id="cartEmpty">Your bag is empty. <a class="cart-linkbtn" href="{prefix}shop-catalog/">← CONTINUE SHOPPING</a></div>
            <div id="cartItems"></div>
          </div>
          <aside class="cart-summary"><div class="cart-sum-card">
            <h2 class="cart-sum-title">ORDER SUMMARY</h2>
            <div class="cart-sum-row"><span>Subtotal</span><span id="cartSubtotal">0.00</span></div>
            <div class="cart-sum-row"><span>Delivery</span><span>Free Delivery</span></div>
            <div class="cart-sum-row cart-sum-total"><span>Order Total</span><span id="cartTotal">0.00</span></div>
            <div class="cart-sum-vat">Inclusive of VAT</div>
            <div class="cart-tabby"><img src="{prefix}assets/img/pay/logo_green.png" alt="Tabby" width="80" height="24" loading="lazy"><span>Pay later with <b>Tabby</b>.</span><a href="https://tabby.ai/" target="_blank" rel="noopener noreferrer">Learn more</a></div>
            <a class="cart-checkout-btn" href="{prefix}checkout/">CONTINUE TO CHECKOUT</a>
          </div></aside>
        </div>
        <section class="cart-maylike">
          <div class="section-head cart-maylike-head"><h2>You May Also Like</h2><a href="{prefix}deal-of-the-week/">View All</a></div>
          <div class="product-grid">{_cards}</div>
        </section>"""
        main = f"""    <section class="section cart-page"><div class="container">
      {breadcrumb_html([("Cart", None)], prefix)}
      {body}
    </div></section>"""
        return page_shell("Cart | Asghar Furniture", "Your shopping bag at Asghar Furniture.", path, prefix, main)
    if path == "checkout":
        _areas_json = json.dumps(CHECKOUT_AREAS, ensure_ascii=False).replace("</", "<\\/")
        body = f"""<div class="ck-grid">
          <div class="ck-main">
            <div class="af-card" id="ckEmptyCard" hidden>
              <h2 class="af-h2">Your cart is empty</h2>
              <p class="af-help">Add items to your cart and come back to checkout.</p>
              <div class="af-action-row"><a class="af-btn af-btn-primary" href="{prefix}">Continue shopping</a></div>
            </div>
            <form id="ckFormWrap" action="{prefix}api/checkout" method="post" novalidate>
              <p class="sandbox-notice" data-sandbox-notice hidden>Sandbox preview: checkout and payments are disabled. No order will be created.</p>
              <div class="af-card">
                <h2 class="af-h2">Contact information</h2>
                <div class="af-field"><label class="af-label" for="ckEmail">Email address *</label>
                  <input class="af-input" id="ckEmail" name="email" type="email" placeholder="name@email.com" autocomplete="email" maxlength="254" aria-describedby="errEmail" required>
                  <p class="af-error" id="errEmail" hidden></p></div>
                <div class="coupon-bar">
                  <input class="af-input" id="ckCoupon" type="text" placeholder="Coupon code" aria-label="Coupon code">
                  <button type="button" class="af-btn af-btn-primary" id="ckCouponApply">Apply</button>
                </div>
                <div class="coupon-applied" id="ckCouponApplied" hidden><span class="af-help coupon-ok">Coupon <b id="ckCouponCode"></b> applied.</span><button type="button" class="coupon-remove" id="ckCouponRemove">Remove</button></div>
                <p class="af-help af-error" id="ckCouponMsg" hidden></p>
              </div>
              <div class="af-card">
                <h2 class="af-h2">Billing &amp; Delivery</h2>
                <div class="af-row af-row-2">
                  <div class="af-field"><label class="af-label" for="ckFirst">First Name *</label>
                    <input class="af-input" id="ckFirst" name="first" type="text" placeholder="First name" autocomplete="given-name" maxlength="100" aria-describedby="errFirst" required>
                    <p class="af-error" id="errFirst" hidden></p></div>
                  <div class="af-field"><label class="af-label" for="ckLast">Last Name</label>
                    <input class="af-input" id="ckLast" name="last" type="text" placeholder="Last name" autocomplete="family-name" maxlength="100"></div>
                </div>
                <div class="af-row af-row-2">
                  <div class="af-field"><label class="af-label" for="ckPhone">Phone number *</label>
                    <div class="ck-phone-wrap"><span class="ck-phone-prefix">+971</span><input class="af-input" id="ckPhone" name="phone" type="tel" placeholder="Phone number" autocomplete="tel" inputmode="tel" maxlength="20" aria-describedby="errPhone" required></div>
                    <p class="af-error" id="errPhone" hidden></p></div>
                  <div class="af-field"><label class="af-label" for="ckCity">City / Emirate *</label>
                    <select class="af-input" id="ckCity" name="city" aria-describedby="errCity" required><option value="">Select city / emirate</option></select>
                    <p class="af-error" id="errCity" hidden></p></div>
                </div>
                <div class="af-row">
                  <div class="af-field"><label class="af-label" for="ckArea">Area *</label>
                    <select class="af-input" id="ckArea" name="area" aria-describedby="errArea" disabled required><option value="">Select city first</option></select>
                    <p class="af-error" id="errArea" hidden></p></div>
                </div>
                <div class="af-field"><label class="af-label" for="ckAddress1">Address Line 1 *</label>
                  <input class="af-input" id="ckAddress1" name="address1" type="text" placeholder="Street, Building, Flat" autocomplete="address-line1" maxlength="200" aria-describedby="errAddress1" required>
                  <p class="af-error" id="errAddress1" hidden></p></div>
                <div class="af-field"><label class="af-label" for="ckAddress2">Address Line 2</label>
                  <input class="af-input" id="ckAddress2" name="address2" type="text" placeholder="Landmark, etc." autocomplete="address-line2" maxlength="200"></div>
              </div>
              <div class="af-card">
                <h2 class="af-h2">Choose a Payment Gateway</h2>
                <div class="pay-list">
                  <label class="pay-row"><input type="radio" name="pay" value="tabby" checked><span class="pay-dot" aria-hidden="true"></span><span class="pay-mid"><span class="pay-title">Pay in 4 with <b>Tabby</b></span><span class="pay-sub">No interest, no fees</span></span><span class="pay-right"><img src="{prefix}assets/img/pay/logo_green.png" alt="Tabby" width="80" height="24" loading="lazy"></span></label>
                  <label class="pay-row"><input type="radio" name="pay" value="tamara"><span class="pay-dot" aria-hidden="true"></span><span class="pay-mid"><span class="pay-title">Split in 4 with <b>Tamara</b></span><span class="pay-sub">No interest, no fees</span></span><span class="pay-right"><img src="{prefix}assets/img/pay/tamarasvg.svg" alt="Tamara" width="80" height="24" loading="lazy"></span></label>
                  <label class="pay-row"><input type="radio" name="pay" value="ccavenue"><span class="pay-dot" aria-hidden="true"></span><span class="pay-mid"><span class="pay-title"><b>CCAvenue</b></span><span class="pay-sub">Visa / MasterCard / AMEX</span></span><span class="pay-right"><img src="{prefix}assets/img/pay/ccavenue.webp" alt="CCAvenue" width="90" height="26" loading="lazy"></span></label>
                  <label class="pay-row"><input type="radio" name="pay" value="paypal"><span class="pay-dot" aria-hidden="true"></span><span class="pay-mid"><span class="pay-title"><b>PayPal</b></span><span class="pay-sub">Wallet / Card</span></span><span class="pay-right"><img src="{prefix}assets/img/pay/paypal.webp" alt="PayPal" width="90" height="26" loading="lazy"></span></label>
                  <label class="pay-row" id="ckAppleRow" hidden><input type="radio" name="pay" value="applepay"><span class="pay-dot" aria-hidden="true"></span><span class="pay-mid"><span class="pay-title"><b>Apple Pay</b></span><span class="pay-sub">Fast, secure payment</span></span><span class="pay-right"><img src="{prefix}assets/img/pay/apple_pay.svg" alt="Apple Pay" width="60" height="20" loading="lazy"></span></label>
                </div>
                <div class="af-divider"></div>
                <label class="af-check"><input type="checkbox" id="ckAgree" name="agree" aria-describedby="errAgree" required><span>I agree to the <a class="af-link" href="{prefix}terms-and-conditions/">Terms &amp; Conditions</a> and <a class="af-link" href="{prefix}privacy-policy/">Privacy Policy</a>.</span></label>
                <p class="af-error" id="errAgree" hidden></p>
                <div class="af-action-row"><button type="submit" class="af-btn af-btn-primary ck-place-btn" id="ckPlaceOrder">Place Order</button></div>
                <p class="af-help af-error" id="ckPayErr" role="status" aria-live="polite" hidden></p>
                <div id="ckCcavWrap" hidden>
                  <h2 class="af-h2" style="font-size:18px;margin:24px 0 8px">Secure card payment</h2>
                  <p class="af-help" style="margin-bottom:12px">Please enter your card details below to complete your payment via CCAvenue.</p>
                  <iframe id="ckCcavFrame" name="ccavenue_iframe" title="CCAvenue Payment" referrerpolicy="no-referrer" style="width:100%;min-height:600px;border:1px solid #e5e7eb;border-radius:12px;background:#fff"></iframe>
                </div>
                <div class="ck-wa-fallback" id="ckWaFallback" hidden>
                  <p class="af-help">Could not contact server. Please try again — or send your order on WhatsApp and our team will confirm it.</p>
                  <a class="btn btn-whatsapp" id="ckWaSend" href="https://wa.me/971800274427" target="_blank" rel="noopener noreferrer">Send order on WhatsApp</a>
                </div>
              </div>
            </form>
            <div class="af-card" id="ckSuccess" hidden>
              <h2 class="af-h2">Order created.</h2>
              <p class="af-help">Thank you — we have received your order. Our team will contact you shortly to confirm the details.</p>
              <div class="af-action-row"><a class="af-btn af-btn-primary" href="{prefix}shop-catalog/">Continue Shopping</a></div>
            </div>
          </div>
          <aside class="checkout-aside"><div class="af-card ck-summary-card">
            <div id="ckMiniItems"></div>
            <div class="af-divider"></div>
            <div class="summary-list">
              <div class="summary-row"><span>Subtotal</span><span id="ckSubtotal">0.00</span></div>
              <div class="summary-row"><span>Delivery</span><span id="ckDelivery">Free</span></div>
              <div class="summary-row" id="ckDiscountRow" hidden><span id="ckDiscountLabel">Discount</span><span id="ckDiscount">0.00</span></div>
              <div class="summary-row summary-row-total"><span>Total (Incl. VAT)</span><span id="ckTotal">0.00</span></div>
            </div>
          </div></aside>
        </div>
        <script type="application/json" id="afCheckoutAreas">{_areas_json}</script>"""
        main = f"""    <section class="section checkout-page"><div class="container">
      {breadcrumb_html([("Checkout", None)], prefix)}
      <h1 class="checkout-title">Checkout</h1>
      {body}
    </div></section>"""
        return page_shell("Checkout | Asghar Furniture", "Secure checkout at Asghar Furniture.", path, prefix, main)
    if path == "customization/thank-you":
        body = f"""<div class="placeholder-card"><h1>Thank You</h1>
          <p>We have received your request. Our team will contact you shortly to confirm the details.</p>
          <p><a class="btn btn-gold" href="{prefix}shop-catalog/">Continue Shopping</a></p></div>"""
        main = f"""    <section class="section"><div class="container">
      {breadcrumb_html([("Thank You", None)], prefix)}
      {body}
    </div></section>"""
        return page_shell("Customization | Thank You | Asghar Furniture", "Thank you — Asghar Furniture has received your customization request.", path, prefix, main)
    body = f'<p>{esc(text)}</p><p><a class="btn btn-gold" href="{prefix}shop-catalog/">Browse the Catalog</a></p>'
    main = f"""    <section class="section"><div class="container">
      {breadcrumb_html([(label, None)], prefix)}
      <div class="placeholder-card"><h1>{esc(label)}</h1>{body}</div>
    </div></section>"""
    return page_shell(f"{label} | Asghar Furniture", text, path, prefix, main)

ROBOTS_TXT = """# Asghar Furniture LLC
# https://www.asgharfurniture.ae/
# Last updated: 2026-12-04

# Allow search engines and AI crawlers
User-agent: *
Allow: /

# Block low-SEO utility pages
Disallow: /cart$
Disallow: /cart/
Disallow: /checkout$
Disallow: /checkout/
Disallow: /account$
Disallow: /account/
Disallow: /wishlist$
Disallow: /wishlist/
Disallow: /login$
Disallow: /login/
Disallow: /order-tracking$
Disallow: /order-tracking/
Disallow: /search$
Disallow: /search/
Disallow: /customization/thank-you/
Disallow: /b2b_test_enquiry/

# Sitemap location
Sitemap: https://www.asgharfurniture.ae/sitemap.xml
"""

def write_page(path, content):
    dest = os.path.join(ROOT, path, "index.html")
    if os.path.isfile(dest):
        with open(dest, encoding="utf-8") as fh:
            if fh.read() == content:
                return
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, "w", encoding="utf-8") as fh:
        fh.write(content)

def main():
    if "--refresh" in sys.argv or not os.path.exists(os.path.join(DATA_DIR, "products.json")):
        prepare_data()
    products, categories, pages, blog = load_data()
    prod_by_path = {p["path"]: p for p in products}
    cat_by_path = {c["path"]: c for c in categories}
    page_paths = set(cat_by_path) | {p["path"] for p in pages} | {b["path"] for b in blog["posts"]} | {"blog"}
    page_paths |= {u[0] for u in UTILITY_PAGES} | {"furniture-packages/majlis"} | {"furniture-packages/room/" + room for room in PACKAGE_ROOMS}

    public_dir = os.path.join(ROOT, "assets", "data")
    os.makedirs(public_dir, exist_ok=True)
    public_index = json.dumps(search_index(products), ensure_ascii=False, separators=(",", ":")) + "\n"
    index_path = os.path.join(public_dir, "search-index.json")
    if not os.path.isfile(index_path) or open(index_path, encoding="utf-8").read() != public_index:
        with open(index_path, "w", encoding="utf-8") as fh:
            fh.write(public_index)

    if "--products-only" in sys.argv:
        for p in products:
            write_page(p["path"], build_product(p, prod_by_path, cat_by_path, page_paths, products))
        print(f"checked {len(products)} product pages")
        return

    if "--categories-only" in sys.argv:
        changed = False
        for cat in categories:
            image = category_hero(cat["path"], cat.get("banner"), cat.get("members"), prod_by_path)
            if cat.get("banner") != image:
                cat["banner"] = image
                changed = True
        if changed:
            with open(os.path.join(DATA_DIR, "categories.json"), "w", encoding="utf-8") as fh:
                json.dump(categories, fh, ensure_ascii=False, indent=1)
        for cat in categories:
            write_page(cat["path"], build_category(cat, prod_by_path, cat_by_path, page_paths))
        print(f"built {len(categories)} category pages")
        return

    count = 0
    for cat in categories:
        write_page(cat["path"], build_category(cat, prod_by_path, cat_by_path, page_paths)); count += 1
    for p in products:
        write_page(p["path"], build_product(p, prod_by_path, cat_by_path, page_paths, products)); count += 1
    enquiry_form_spec = next((p.get("form") for p in pages if p["path"] == "contact"), None)
    for pg in pages:
        write_page(pg["path"], build_static(pg, enquiry_form_spec)); count += 1
    for room in PACKAGE_ROOMS:
        write_page("furniture-packages/room/" + room, build_package_room(room, pages)); count += 1
    write_page("furniture-packages/majlis", build_majlis_packages(pages, categories, products)); count += 1
    for post in blog["posts"]:
        write_page(post["path"], build_blog_post(post, blog["posts"])); count += 1
    write_page("blog", build_blog_index(blog)); count += 1
    for path, label, text in UTILITY_PAGES:
        write_page(path, build_utility(path, label, text, products, categories)); count += 1

    # sitemap.xml (copied locations on the canonical domain)
    excluded = {u[0] for u in UTILITY_PAGES}
    all_paths = [""] + sorted(page_paths - excluded) + sorted(prod_by_path)
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for p in all_paths:
        loc = f"{BASE}/{p}/" if p else f"{BASE}/"
        sm.append(f"  <url><loc>{loc}</loc></url>")
    sm.append("</urlset>")
    open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8").write("\n".join(sm) + "\n")
    open(os.path.join(ROOT, "robots.txt"), "w", encoding="utf-8").write(ROBOTS_TXT)

    # Point homepage links at local pages (same URL paths)
    home_path = os.path.join(ROOT, "index.html")
    home = open(home_path, encoding="utf-8").read()
    local_paths = page_paths | set(prod_by_path)
    def repl(m):
        target = m.group(1).strip("/")
        if target in local_paths:
            return f'href="{target}/"' if target else 'href="./"'
        return m.group(0)
    home2 = re.sub(r'href="https://www\.asgharfurniture\.ae/([^"]*)"', repl, home)
    if home2 != home:
        open(home_path, "w", encoding="utf-8").write(home2)

    print(f"built {count} pages + sitemap.xml + robots.txt")
    print(f"  products={len(products)} categories={len(categories)} static={len(pages)} blog_posts={len(blog['posts'])}")

if __name__ == "__main__":
    main()
