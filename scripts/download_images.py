#!/usr/bin/env python3
"""Download + optimize images for the full site copy.

- Product main photo -> assets/img/products/<slug>.webp   (800w, WebP q70)
  (54 homepage products reuse the images already in the repo)
- Blog hero photo    -> assets/img/blog/<slug>.webp       (1000w, q70)
- Static-page images -> assets/img/pages/<basename>.webp  (900w, q70)
- Category banner    -> assets/img/banners/category-default.webp

Gallery photos beyond the main one are preserved as URLs in data/products.json
(keeping the repo lean); product pages link the main photo locally.

Output: /tmp/image_map.json
"""
import io, json, os, re, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from PIL import Image

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")
BASE = "https://www.asgharfurniture.ae"
ROOT = "/home/user/asghar-furniture"

def fetch_bytes(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read()

def optimize(raw, dest, max_w, q=70):
    im = Image.open(io.BytesIO(raw))
    if im.mode in ("RGBA", "P"):
        im = im.convert("RGB")
    elif im.mode != "RGB":
        im = im.convert("RGB")
    if im.width > max_w:
        im = im.resize((max_w, round(im.height * max_w / im.width)), Image.LANCZOS)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    im.save(dest, "WEBP", quality=q, method=4)
    return dest

def slugify(s):
    s = re.sub(r"[^A-Za-z0-9\-]+", "-", s).strip("-").lower()
    return s or "image"

# --- reuse maps from existing homepage ---
home_html = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
prod_reuse = {}
for href, src in re.findall(r'<article class="card">\s*<a href="https://www\.asgharfurniture\.ae/([^"]+)"><img src="(assets/img/products/[^"]+)"', home_html):
    prod_reuse[href.strip("/")] = src
blog_reuse = {}
for href, src in re.findall(r'<article class="blog-card">\s*<a href="https://www\.asgharfurniture\.ae/([^"]+)"><img src="(assets/img/blog/[^"]+)"', home_html):
    blog_reuse[href.strip("/")] = src
print(f"reuse: products={len(prod_reuse)} blog={len(blog_reuse)}")

data = json.load(open("/tmp/crawl_data.json"))
results = data["results"]

jobs = []          # (kind, key, url, dest_abs, max_w)
prod_img = {}      # path -> repo-relative local path
blog_img = {}
used_prod_names = {}

for r in results:
    if r["kind"] == "product":
        path = r["path"]
        if path in prod_reuse:
            prod_img[path] = prod_reuse[path]
            continue
        slug = slugify(path.split("/")[-1])
        name = slug + ".webp"
        if name in used_prod_names and used_prod_names[name] != path:
            name = slugify(path.split("/")[-2]) + "-" + name
        used_prod_names[name] = path
        rel = f"assets/img/products/{name}"
        prod_img[path] = rel
        jobs.append(("product", path, r["product"]["images"][0], os.path.join(ROOT, rel), 800))
    elif r["kind"] == "blog":
        path = r["path"]
        imgs = [b["src"] for b in r.get("blocks", []) if b["t"] == "img"]
        if path in blog_reuse:
            blog_img[path] = blog_reuse[path]
            continue
        if imgs:
            slug = slugify(path.split("/")[-1])
            rel = f"assets/img/blog/{slug}.webp"
            blog_img[path] = rel
            jobs.append(("blog", path, imgs[0], os.path.join(ROOT, rel), 1000))

# category default banner
jobs.append(("banner", "category-default",
             f"{BASE}/media/banners/category-default.webp",
             os.path.join(ROOT, "assets/img/banners/category-default.webp"), 1600))

# static page inline images (skip home - homepage already local)
page_img = {}
seen_urls = {}
for r in results:
    if r["kind"] != "page" or r["path"] == "":
        continue
    for b in r.get("blocks", []):
        if b["t"] != "img" or not b["src"]:
            continue
        src = b["src"]
        if "ICONS" in src or "/header/" in src or "/footer/" in src:
            continue
        if src in seen_urls:
            page_img[src] = seen_urls[src]
            continue
        base = slugify(os.path.splitext(os.path.basename(src.split("?")[0]))[0])
        rel = f"assets/img/pages/{base}.webp"
        seen_urls[src] = rel
        page_img[src] = rel
        jobs.append(("page", src, src, os.path.join(ROOT, rel), 900))

print(f"download jobs: {len(jobs)} (products {sum(1 for j in jobs if j[0]=='product')}, "
      f"blog {sum(1 for j in jobs if j[0]=='blog')}, page {sum(1 for j in jobs if j[0]=='page')})")

failures = []
done = 0
def run(job):
    kind, key, url, dest, w = job
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        return job, True
    raw = fetch_bytes(url)
    optimize(raw, dest, w)
    return job, True

with ThreadPoolExecutor(max_workers=8) as ex:
    futs = {ex.submit(run, j): j for j in jobs}
    for f in as_completed(futs):
        j = futs[f]
        try:
            f.result()
        except Exception as e:  # noqa
            failures.append({"kind": j[0], "key": j[1], "url": j[2], "error": str(e)})
        done += 1
        if done % 250 == 0:
            print(f"...{done}/{len(jobs)} failures={len(failures)}", flush=True)

# retry failures once sequentially-ish (small threads)
if failures:
    print(f"retrying {len(failures)} failures...")
    still = []
    todo = []
    bykey = {(j[0], j[1]): j for j in jobs}
    for fl in failures:
        j = bykey.get((fl["kind"], fl["key"]))
        if j: todo.append(j)
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = {ex.submit(run, j): j for j in todo}
        for f in as_completed(futs):
            j = futs[f]
            try: f.result()
            except Exception as e: still.append({"kind": j[0], "key": j[1], "url": j[2], "error": str(e)})
    failures = still

out = {"products": prod_img, "blog": blog_img, "pages": page_img, "failures": failures}
json.dump(out, open("/tmp/image_map.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(f"done. failures={len(failures)}")
for f in failures[:15]:
    print("FAIL", f)
# size report
total = 0; count = 0
for sub in ("products", "blog", "pages", "banners"):
    d = os.path.join(ROOT, "assets/img", sub)
    if os.path.isdir(d):
        sz = sum(os.path.getsize(os.path.join(d, x)) for x in os.listdir(d))
        total += sz; count += len(os.listdir(d))
        print(f"{sub}: {len(os.listdir(d))} files {sz/1e6:.1f}MB")
print(f"TOTAL images: {count} files {total/1e6:.1f}MB")
