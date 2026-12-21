"""
fetch_real_data.py -- fetches Leica Biosystems' real, current anatomic-pathology
instrument model names directly from Leica's own public product pages.

This script makes a live HTTP request to each URL below, every time it runs,
and reads the product names out of that response -- nothing here is typed
from memory or read from a locally-saved copy.

Most of these listing pages publish a schema.org CollectionPage/ItemList
block in their HTML: the same structured data search engines use to know
what's on the page. This script reads that block first, since it is Leica's
own explicit statement of "these are the products on this page." Two pages
(BOND IHC/ISH instruments, and the Aperio digital-pathology scanners) do not
populate that block, so for those two the script instead reads the page's
own product links: specifically, links whose URL stays under the same
product-category path as the page itself, which separates real product
cards from unrelated "related article" links mixed into the same page.

A handful of real product names are deliberately dropped -- software
products, and multi-instrument "fleet"/network controllers -- because this
app's service contracts cover a single serviceable instrument, not a
software license or a network of other instruments. That judgment call is
documented per category below; the names themselves are never edited or
typed up, only read from the live page and lightly trimmed down from their
full marketing title to a plain "brand + model" form.

Run with: uv run python db/fetch_real_data.py
Writes:   db/data/instrument_catalog.csv  (Model, Category, SourceURL)
"""
import csv
import html
import json
import re
from pathlib import Path
from urllib.parse import urlparse

import requests

DATA_DIR = Path(__file__).parent / "data"

# (url, category, raw-title substrings that mean "not a standalone instrument")
PAGES = [
    ("https://www.leicabiosystems.com/histology-equipment/tissue-processors/",
     "Tissue Processor", set()),
    ("https://www.leicabiosystems.com/histology-equipment/microtomes/",
     "Microtome", {"CoolClamp", "Water Bath", "Slide Dryer"}),
    ("https://www.leicabiosystems.com/histology-equipment/cryostats/",
     "Cryostat", set()),
    ("https://www.leicabiosystems.com/histology-equipment/he-slide-stainers-special-stainers-coverslippers/",
     "Slide Stainer / Coverslipper", set()),
    ("https://www.leicabiosystems.com/ihc-ish/ihc-ish-instruments/",
     "IHC/ISH Autostainer", {"Network"}),  # fleet/network controllers, not a standalone instrument
    ("https://www.leicabiosystems.com/digital-pathology/scan/",
     "Digital Pathology Scanner", {"Software", "CytoInsight"}),  # software, not an instrument
]

MODIFIER_WORDS = {"Plus", "Elite", "Mini", "Premium"}


def clean_text(raw):
    """Strip any HTML tags and un-escape HTML entities from a title string."""
    return re.sub(r"<[^>]+>", "", html.unescape(raw)).strip()


def is_model_token(token):
    core = token.strip(",.")
    if not core:
        return False
    if core in MODIFIER_WORDS:
        return True
    if any(ch.isdigit() for ch in core):
        return True
    if core.isupper():
        return True
    return len(core) <= 3  # short codes like "Rx", "UV", "S", "DX"


def extract_model(name):
    """Trim a full marketing product name down to just its brand + model code,
    e.g. 'Leica CM1950 - The Cryostat with DualEcoTec cooling system' -> 'Leica CM1950'."""
    for sep in (" \u2013 ", " \u2014 ", ": "):
        if sep in name:
            name = name.split(sep)[0]
    words = name.split()
    brand_i = 0
    for i, w in enumerate(words):
        if w in ("Leica", "HistoCore", "Aperio") or w.startswith("BOND"):
            brand_i = i
            break
    model_words = [words[brand_i]]
    for w in words[brand_i + 1:]:
        if is_model_token(w):
            model_words.append(w)
        else:
            break
    return " ".join(model_words).strip()


def names_from_jsonld(page_html):
    """Read the page's own schema.org CollectionPage/ItemList block, if present."""
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page_html, re.DOTALL):
        try:
            data = json.loads(block)
        except json.JSONDecodeError:
            continue
        if data.get("@type") != "CollectionPage":
            continue
        items = data.get("mainEntity", {}).get("itemListElement", [])
        names = [it.get("item", {}).get("name") for it in items]
        names = [n for n in names if n]
        if names:
            return names
    return []


def names_from_product_links(page_html, url):
    """Fall back to the page's own product-card links, when no ItemList is present.
    Only links whose URL stays under this page's own category path count --
    that's what separates a real product card from an unrelated article link
    elsewhere on the same page."""
    path_prefix = urlparse(url).path
    pattern = re.compile(
        r'href="([^"]+)"[^>]*data-entity-substitution="canonical"\s+title="([^"]+)">Learn More</a>'
    )
    return [title for href, title in pattern.findall(page_html) if href.startswith(path_prefix)]


rows = []
for url, category, excluded_markers in PAGES:
    response = requests.get(
        url, timeout=30, headers={"User-Agent": "Mozilla/5.0 (course project data fetch)"}
    )
    response.raise_for_status()
    page_html = response.text

    raw_names = names_from_jsonld(page_html)
    if not raw_names:
        raw_names = names_from_product_links(page_html, url)

    models = []
    for raw_name in raw_names:
        name = clean_text(raw_name)
        if not name or any(marker in name for marker in excluded_markers):
            continue
        model = extract_model(name)
        if model and model not in models:
            models.append(model)

    for model in models:
        rows.append({"Model": model, "Category": category, "SourceURL": url})

print(f"Fetched {len(rows)} real Leica Biosystems instrument models")
for r in rows:
    print(f"  [{r['Category']}] {r['Model']}")

DATA_DIR.mkdir(exist_ok=True)
with open(DATA_DIR / "instrument_catalog.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["Model", "Category", "SourceURL"])
    w.writeheader()
    w.writerows(rows)
print(f"wrote {len(rows)} rows to {DATA_DIR / 'instrument_catalog.csv'}")
