#!/usr/bin/env python3
"""Prepare a public, sandbox-only GitHub Pages artifact (standard library only)."""

import argparse
import re
import shutil
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parent.parent
DEFAULT_BASE = "https://narendrarathod33-ui.github.io/Asghar-Furniture"
PRODUCTION = "https://www.asgharfurniture.ae"
SKIP = {".git", ".github", ".arena", "_site", "assets", "data", "docs", "deployment", "scripts", "tests", "node_modules", "build", "dist"}
PUBLIC_ASSETS = ("css", "js", "img", "data")


def base_url(value):
    parsed = urlsplit(value)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise argparse.ArgumentTypeError("base URL must be an absolute HTTP(S) URL without credentials, query, or fragment")
    return value.rstrip("/")


def set_attr(tag, name, value):
    pattern = re.compile(r'(\s' + re.escape(name) + r'\s*=\s*)(["\'])(.*?)(\2)', re.I)
    if pattern.search(tag):
        return pattern.sub(lambda m: m.group(1) + m.group(2) + value + m.group(4), tag, count=1)
    return tag[:-1] + f' {name}="{value}">'


def page_url(relative, base):
    if relative.as_posix() == "index.html":
        return base + "/"
    return base + "/" + relative.parent.as_posix().strip("/") + "/"


def rewrite_html(text, relative, base):
    def body(match):
        tag = match.group(0)
        return set_attr(tag, "data-preview", "true")

    def meta(match):
        tag = match.group(0)
        if re.search(r'\bname=["\']robots["\']', tag, re.I):
            return set_attr(tag, "content", "noindex, nofollow, noarchive")
        if re.search(r'\bproperty=["\']og:url["\']', tag, re.I):
            return set_attr(tag, "content", page_url(relative, base))
        if re.search(r'\b(?:property=["\']og:image["\']|name=["\']twitter:image["\'])', tag, re.I):
            return tag.replace(PRODUCTION, base)
        return tag

    def link(match):
        tag = match.group(0)
        if re.search(r'\brel=["\']canonical["\']', tag, re.I):
            return set_attr(tag, "href", page_url(relative, base))
        return tag

    def structured(match):
        return match.group(1) + match.group(2).replace(PRODUCTION, base) + match.group(3)

    text = re.sub(r'<body\b[^>]*>', body, text, count=1, flags=re.I)
    text = re.sub(r'<meta\b[^>]*>', meta, text, flags=re.I)
    text = re.sub(r'<link\b[^>]*>', link, text, flags=re.I)
    text = re.sub(r'(<script\b[^>]*type=["\']application/ld\+json["\'][^>]*>)(.*?)(</script>)', structured, text, flags=re.I | re.S)
    return text


def prepare(output, base):
    output = output.resolve()
    if output == ROOT or output in ROOT.parents or output == Path(output.anchor):
        raise ValueError("output must not be the repository root or one of its parents")
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True)

    pages = 0
    for source in sorted(ROOT.rglob("index.html")):
        relative = source.relative_to(ROOT)
        if any(part.startswith((".", "_")) or part in SKIP for part in relative.parts[:-1]):
            continue
        destination = output / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(rewrite_html(source.read_text(encoding="utf-8"), relative, base), encoding="utf-8")
        pages += 1

    for name in PUBLIC_ASSETS:
        source = ROOT / "assets" / name
        if not source.is_dir():
            raise FileNotFoundError(source)
        shutil.copytree(source, output / "assets" / name)
    if not (output / "assets/data/search-index.json").is_file():
        raise FileNotFoundError("sanitized search index is missing; run scripts/build_site.py first")

    sitemap = (ROOT / "sitemap.xml").read_text(encoding="utf-8").replace(PRODUCTION, base)
    (output / "sitemap.xml").write_text(sitemap, encoding="utf-8")
    (output / "robots.txt").write_text(f"User-agent: *\nDisallow: /\nSitemap: {base}/sitemap.xml\n", encoding="utf-8")
    (output / ".nojekyll").write_text("", encoding="utf-8")
    print(f"Prepared {pages} sandbox pages and public assets at {output}")
    print(f"GitHub Pages URL: {base}/")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "_site")
    parser.add_argument("--base-url", type=base_url, default=DEFAULT_BASE)
    args = parser.parse_args()
    prepare(args.output, args.base_url)


if __name__ == "__main__":
    main()
