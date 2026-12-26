#!/usr/bin/env python3
"""Check every generated product page against the catalog's size variants."""

import json
import re
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


class ProductPage(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_size = False
        self.options = {}
        self.variant_map = {}
        self.price = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "section" and "pd-page" in (attrs.get("class") or "").split():
            self.price = attrs.get("data-price")
            self.variant_map = json.loads(attrs.get("data-variant-map") or "{}")
        if tag == "select" and attrs.get("id") == "pdSize":
            self.in_size = True
        if tag == "option" and self.in_size:
            self.options[attrs.get("value")] = float(attrs.get("data-price", "nan"))

    def handle_endtag(self, tag):
        if tag == "select" and self.in_size:
            self.in_size = False


def described_sizes(product):
    """Independent check for unambiguous two-option catalog descriptions."""
    try:
        if int(product.get("offer_count") or 0) != 2:
            return {}
        low, high = float(product.get("price")), float(product.get("price_high"))
    except (TypeError, ValueError):
        return {}
    if high <= low:
        return {}
    path = set(product["path"].split("/"))
    text = str(product.get("description") or "").replace("\\n", "\n")
    options = {}
    if "dining-sets" in path:
        for match in re.finditer(r"\bDining\s+Set\s*:?\s*1\s*\+\s*(\d+)\s*Seater\b", text, re.I):
            n = int(match.group(1)); options[n] = f"Dining Set 1 + {n} Seater"
        for match in re.finditer(r"\bSet\s+Includes\s*:\s*1\s*Table\s*\+\s*(\d+)\s*Chairs?\b", text, re.I):
            n = int(match.group(1)); options[n] = f"Dining Set 1 + {n} Seater"
    if "dining-tables" in path:
        for match in re.finditer(r"(?im)^\s*(\d+)\s*Seater\s+Table\s*:", text):
            n = int(match.group(1)); options[n] = f"{n} Seater"
    if "wardrobes" in path:
        for match in re.finditer(r"\b(\d+)\s*[- ]?\s*Doors?\s*:", text, re.I):
            n = int(match.group(1)); options[n] = f"{n} Door"
    if path & {"sofas", "sectional-sofas"}:
        for match in re.finditer(r"(?im)^\s*(\d+)\s*Seater(?:\s+Sofa)?\s*:", text):
            n = int(match.group(1)); options[n] = f"{n} Seater"
    if len(options) != 2:
        return {}
    ordered = sorted(options)
    return {options[ordered[0]]: low, options[ordered[1]]: high}


def main():
    products = json.loads((ROOT / "data/products.json").read_text(encoding="utf-8"))
    variants = json.loads((ROOT / "data/variants.json").read_text(encoding="utf-8"))
    errors = []
    counts = Counter()
    for product in products:
        path = product["path"]
        page_path = ROOT / path / "index.html"
        if not page_path.is_file():
            errors.append(f"{path}: missing product page")
            continue
        page = ProductPage()
        page.feed(page_path.read_text(encoding="utf-8"))
        variant = variants.get(product["slug"]) or {}
        official = variant.get("sizes") or []
        colors = variant.get("colors") or []
        default_color = colors[0].get("name", "") if colors else ""
        combos = variant.get("combos") or {}
        expected = {}
        for size in official:
            label = size.get("label")
            if label:
                expected[label] = float(combos.get(label + "|" + default_color, size["price"]))
        if not expected and variant.get("type") == "variable":
            expected = described_sizes(product)
        if not expected:
            continue
        counts[product.get("parent_path", "unknown")] += 1
        if set(page.options) != set(expected):
            errors.append(f"{path}: expected {sorted(expected)}, found {sorted(page.options)}")
            continue
        for label, price in expected.items():
            if page.options[label] != price:
                errors.append(f"{path}: {label} expected AED {price:g}, found AED {page.options[label]:g}")
            if label + "|" not in page.variant_map:
                errors.append(f"{path}: missing price map for {label}")
        if page.options and next(iter(page.options.values())) != float(product.get("price")):
            errors.append(f"{path}: default size price does not match advertised starting price")
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"Checked {len(products)} products; {sum(counts.values())} size-enabled products across {len(counts)} categories.")
    for category, count in sorted(counts.items()):
        print(f"  {category}: {count}")


if __name__ == "__main__":
    main()
