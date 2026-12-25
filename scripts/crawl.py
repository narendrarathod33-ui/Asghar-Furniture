#!/usr/bin/env python3
"""Crawl asgharfurniture.ae (sitemap + enquiry pages) and extract structured content.

Output: /tmp/crawl_data.json (products, categories, blog_posts, pages, failures)
Run once to snapshot the live site content into the repo data files.
"""
import json, re, sys, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed
from bs4 import BeautifulSoup

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")
BASE = "https://www.asgharfurniture.ae"
EXTRA = [f"{BASE}/enquiry/{s}/" for s in ("flooring", "curtains", "wallpapers", "wall-art")]

def fetch(url, tries=3):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8", "ignore")
        except Exception as e:  # noqa
            last = e
            time.sleep(1.5 * (i + 1))
    raise last

def abs_url(src):
    if not src:
        return ""
    src = src.strip()
    if src.startswith("//"):
        return "https:" + src
    if src.startswith("/"):
        return BASE + src
    return src

def parse_ld(html):
    out = []
    for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
        try:
            d = json.loads(raw.strip())
        except Exception:
            continue
        if isinstance(d, list):
            out += [x for x in d if isinstance(x, dict)]
        elif isinstance(d, dict):
            # handle @graph
            if "@graph" in d:
                out += [x for x in d["@graph"] if isinstance(x, dict)]
            else:
                out.append(d)
    return out

def extract_blocks(main):
    """Ordered content blocks from <main>: headings, paragraphs, list items, images."""
    blocks = []
    if main is None:
        return blocks
    seen_img = set()
    for el in main.find_all(["h1", "h2", "h3", "h4", "p", "li", "blockquote", "img"]):
        if el.name == "img":
            src = abs_url(el.get("src") or el.get("data-src") or "")
            if src and src not in seen_img:
                seen_img.add(src)
                blocks.append({"t": "img", "src": src, "alt": (el.get("alt") or "").strip()})
            continue
        # skip li handled below via parent check is unnecessary; li found directly
        txt = re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip()
        if not txt:
            continue
        # avoid duplicating text of a parent block captured via <p> containing nested same text
        if blocks and blocks[-1].get("text") == txt:
            continue
        blocks.append({"t": el.name, "text": txt})
    return blocks

def process(url):
    path = url[len(BASE):].strip("/")  # e.g. living-room/sofas/x
    segs = path.split("/") if path else []
    html = fetch(url)
    soup = BeautifulSoup(html, "html.parser")
    title_el = soup.title.string.strip() if soup.title and soup.title.string else ""
    meta = soup.find("meta", attrs={"name": "description"})
    meta_desc = (meta.get("content") or "").strip() if meta else ""
    main = soup.find("main") or soup.body
    lds = parse_ld(html)
    rec = {"url": url, "path": path, "title": title_el, "meta_description": meta_desc}

    is_blog_post = len(segs) == 2 and segs[0] == "blog"
    is_product = len(segs) >= 3 and segs[0] != "blog"

    # Collection members (categories / landings)
    for d in lds:
        if d.get("@type") == "CollectionPage":
            items = (((d.get("mainEntity") or {}).get("itemListElement")) or [])
            rec["members"] = [{"name": i.get("name", ""), "url": i.get("url", "")} for i in items if isinstance(i, dict)]
            rec["collection_name"] = d.get("name", "")

    if is_product:
        prod = next((d for d in lds if d.get("@type") == "Product"), {})
        offers = prod.get("offers") or {}
        price = offers.get("price") or offers.get("lowPrice") or ""
        high = offers.get("highPrice") or price
        imgs = prod.get("image") or []
        if isinstance(imgs, str):
            imgs = [imgs]
        rec["kind"] = "product"
        rec["product"] = {
            "name": prod.get("name", ""),
            "sku": prod.get("sku", ""),
            "category_label": prod.get("category", ""),
            "description": prod.get("description", ""),
            "images": imgs,
            "price": str(price), "price_high": str(high),
            "offer_count": offers.get("offerCount", 1),
            "availability": offers.get("availability", ""),
        }
    elif is_blog_post:
        rec["kind"] = "blog"
        rec["blocks"] = extract_blocks(main)
    else:
        rec["kind"] = "page"
        rec["blocks"] = extract_blocks(main)
        # banner-ish images anywhere (categories/banners folders)
        cand = []
        for im in soup.find_all("img"):
            src = abs_url(im.get("src") or im.get("data-src") or "")
            if "/media/banners/" in src or "/media/categories/" in src or "/media/category" in src:
                if src not in cand:
                    cand.append(src)
        rec["banner_candidates"] = cand[:3]
    return rec

def main():
    sm = fetch(f"{BASE}/sitemap.xml")
    urls = re.findall(r"<loc>(.*?)</loc>", sm)
    seen, uniq = set(), []
    for u in urls:
        u = u.strip()
        if u not in seen:
            seen.add(u); uniq.append(u)
    for u in EXTRA:
        if u not in seen:
            uniq.append(u)
    print(f"URLs to crawl: {len(uniq)}", flush=True)
    results, failures = [], []
    done = 0
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(process, u): u for u in uniq}
        for f in as_completed(futs):
            u = futs[f]
            try:
                results.append(f.result())
            except Exception as e:  # noqa
                failures.append({"url": u, "error": str(e)})
            done += 1
            if done % 150 == 0:
                print(f"...{done}/{len(uniq)} failures={len(failures)}", flush=True)
    results.sort(key=lambda r: r["url"])
    out = {"results": results, "failures": failures}
    with open("/tmp/crawl_data.json", "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False)
    kinds = {}
    for r in results:
        kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1
    print("kinds:", kinds, "failures:", len(failures))
    for f in failures[:20]:
        print("FAIL", f)

if __name__ == "__main__":
    main()
