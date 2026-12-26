#!/usr/bin/env python3
"""Offline static storefront audit. Uses only the Python standard library."""

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parent.parent
SKIP = {".git", ".arena", "node_modules", "__pycache__", ".venv", "build", "dist", "_site"}
BASE = "https://www.asgharfurniture.ae"
SECRET_PATTERNS = {
    "private key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
    "AWS access key": re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    "live Stripe key": re.compile(r"\b(?:sk|rk)_live_[A-Za-z0-9]{16,}\b"),
    "Google API key": re.compile(r"\bAIza[A-Za-z0-9_-]{35}\b"),
    "JWT": re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"),
}


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__(convert_charrefs=True)
        self.path = path
        self.ids = set()
        self.duplicates = []
        self.refs = []
        self.images = []
        self.forms = []
        self.scripts = []
        self.iframes = []
        self.meta = {}
        self.canonical = []
        self.title = ""
        self.h1 = 0
        self._capture = None
        self._script = None
        self._title = []
        self._h1 = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        identifier = attrs.get("id")
        if identifier:
            if identifier in self.ids:
                self.duplicates.append(identifier)
            self.ids.add(identifier)
        if tag == "title":
            self._capture = tag
        if tag == "h1":
            self.h1 += 1
        if tag == "meta":
            name = attrs.get("name") or attrs.get("property")
            if name:
                self.meta[name.lower()] = attrs.get("content", "")
        if tag == "link" and attrs.get("rel") == "canonical":
            self.canonical.append(attrs.get("href", ""))
        if tag == "img":
            self.images.append(attrs)
        if tag == "form":
            self.forms.append(attrs)
        if tag == "iframe":
            self.iframes.append(attrs)
        if tag == "script":
            self._script = {"type": attrs.get("type", "").lower(), "src": attrs.get("src", ""), "text": []}
            self.scripts.append(self._script)
        for key in ("href", "src", "action", "poster"):
            if key not in attrs or not attrs[key]:
                continue
            value = attrs[key]
            if key == "href" and value == "#":
                self.refs.append((tag, key, value, "empty fragment"))
            else:
                self.refs.append((tag, key, value, ""))
        if tag == "a" and attrs.get("target", "").lower() == "_blank":
            rel = set((attrs.get("rel") or "").lower().split())
            if not rel.intersection({"noopener", "noreferrer"}):
                self.refs.append((tag, "target", attrs.get("href", ""), "unsafe blank target"))

    def handle_data(self, data):
        if self._capture == "title":
            self._title.append(data)
        if self._script is not None:
            self._script["text"].append(data)

    def handle_endtag(self, tag):
        if tag == "title":
            self._capture = None
            self.title = "".join(self._title).strip()
        if tag == "script":
            if self._script is not None:
                self._script["text"] = "".join(self._script["text"])
            self._script = None


def route(path):
    relative = path.relative_to(ROOT).as_posix()
    return "/" if relative == "index.html" else "/" + relative.removesuffix("index.html")


def target(path, value):
    parsed = urlsplit(value)
    if parsed.scheme or parsed.netloc:
        return None, parsed.fragment
    raw = unquote(parsed.path)
    if raw.startswith("/"):
        destination = raw.lstrip("/")
    elif raw:
        destination = str((Path(route(path).lstrip("/")) / raw)).replace("\\", "/")
        destination = str(Path(destination)).removeprefix("./")
    else:
        destination = path.relative_to(ROOT).as_posix()
    candidate = (ROOT / destination).resolve()
    if not candidate.is_relative_to(ROOT):
        return candidate, parsed.fragment
    if candidate.is_dir():
        candidate = candidate / "index.html"
    if not candidate.suffix and not candidate.exists():
        candidate = candidate / "index.html"
    return candidate, parsed.fragment


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    args = parser.parse_args()
    paths = sorted(p for p in ROOT.rglob("*.html") if not any(part in SKIP for part in p.relative_to(ROOT).parts))
    pages = {}
    for path in paths:
        page = Page(path)
        page.feed(path.read_text(encoding="utf-8"))
        pages[path] = page
    issues = []
    counts = Counter(pages=len(pages))
    for path, page in pages.items():
        label = path.relative_to(ROOT).as_posix()
        if not page.title:
            issues.append((label, "missing title"))
        if not page.meta.get("description", "").strip():
            issues.append((label, "missing description"))
        if page.h1 != 1:
            issues.append((label, f"expected one H1, found {page.h1}"))
        if page.duplicates:
            issues.append((label, "duplicate IDs: " + ", ".join(page.duplicates)))
        if len(page.canonical) != 1:
            issues.append((label, f"expected one canonical, found {len(page.canonical)}"))
        if page.canonical and not page.canonical[0].startswith(BASE + "/"):
            issues.append((label, "unexpected canonical: " + page.canonical[0]))
        if page.meta.get("robots", "").startswith("noindex"):
            counts["noindex"] += 1
        for img in page.images:
            counts["images"] += 1
            if "alt" not in img:
                issues.append((label, "image missing alt: " + img.get("src", "")))
            if img.get("loading") == "lazy":
                counts["lazy images"] += 1
        for form in page.forms:
            counts["forms"] += 1
            action = form.get("action", "")
            if action and (urlsplit(action).scheme or urlsplit(action).netloc):
                issues.append((label, "external form action: " + action))
        for script in page.scripts:
            if script["type"] in ("application/json", "application/ld+json"):
                try:
                    json.loads(script["text"])
                except (ValueError, TypeError):
                    issues.append((label, "invalid JSON script"))
            elif not script["src"] and script["text"].strip():
                issues.append((label, "inline executable script"))
        for frame in page.iframes:
            if frame.get("src") and (urlsplit(frame["src"]).scheme or urlsplit(frame["src"]).netloc):
                issues.append((label, "external iframe loaded without consent: " + frame["src"]))
        for tag, key, value, problem in page.refs:
            if problem:
                issues.append((label, problem + ": " + value))
                continue
            if value.startswith(("mailto:", "tel:", "data:", "javascript:")):
                if value.startswith("javascript:"):
                    issues.append((label, "javascript URL"))
                continue
            parsed = urlsplit(value)
            if parsed.scheme or parsed.netloc:
                if tag == "a" and key == "href" and parsed.netloc == "www.asgharfurniture.ae":
                    issues.append((label, "same-domain link should be relative: " + value))
                continue
            if key == "action" and re.search(r"(?:^|/)api/(?:newsletter/subscribe|forms/enquiry|forms/customization|checkout)$", parsed.path):
                continue
            if value.startswith("#"):
                if unquote(parsed.fragment) not in page.ids:
                    issues.append((label, "broken fragment: " + value))
                continue
            destination, fragment = target(path, value)
            if destination is None:
                continue
            if not destination.is_file():
                issues.append((label, "broken local reference: " + value))
            elif fragment and destination in pages and unquote(fragment) not in pages[destination].ids:
                issues.append((label, "broken target fragment: " + value))
    sitemap = ROOT / "sitemap.xml"
    if sitemap.exists():
        entries = ET.parse(sitemap).getroot()
        locs = [node.text for node in entries.iter() if node.tag.endswith("loc") and node.text]
        counts["sitemap URLs"] = len(locs)
        for loc in locs:
            if not loc.startswith(BASE + "/"):
                issues.append(("sitemap.xml", "unexpected URL: " + loc))
            parsed = urlsplit(loc)
            if parsed.path.startswith(("/cart", "/checkout", "/account", "/login", "/wishlist", "/order-tracking", "/search", "/customization/thank-you", "/b2b_test_enquiry")):
                issues.append(("sitemap.xml", "utility or redirect in sitemap: " + loc))
            destination = ROOT / parsed.path.lstrip("/") / "index.html"
            if not destination.is_file():
                issues.append(("sitemap.xml", "missing sitemap target: " + loc))
    for folder in (ROOT / "assets", ROOT / "data", ROOT / "scripts"):
        for path in folder.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in {".js", ".json", ".py", ".css", ".svg", ".md", ".html"} or any(part in SKIP for part in path.relative_to(ROOT).parts):
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            for name, pattern in SECRET_PATTERNS.items():
                if pattern.search(text):
                    issues.append((path.relative_to(ROOT).as_posix(), "possible " + name))
    result = {"counts": dict(counts), "issues": issues}
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        for key, value in counts.items():
            print(f"{key}: {value:,}")
        if issues:
            print(f"{len(issues)} issue(s):")
            for path, issue in issues:
                print(f"- {path}: {issue}")
        else:
            print("No issues found.")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
