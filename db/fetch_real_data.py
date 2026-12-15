"""
fetch_real_data.py — extracts Leica Biosystems' real, current anatomic-pathology
instrument model names from Leica's own public product pages.

Source pages (fetched 2026-12-13, saved verbatim in db/data/raw_sources/):
  - https://www.leicabiosystems.com/histology-equipment/tissue-processors/
  - https://www.leicabiosystems.com/histology-equipment/microtomes/
  - https://www.leicabiosystems.com/histology-equipment/cryostats/
  - https://www.leicabiosystems.com/histology-equipment/he-slide-stainers-special-stainers-coverslippers/
  - https://www.leicabiosystems.com/ihc-ish/ihc-ish-instruments/
  - https://www.leicabiosystems.com/digital-pathology/scan/

This script reads those saved pages and pulls out the product names (lines
starting with "### "), which is exactly where each page's own product cards
name each instrument. It then drops entries that are not physical capital
instruments this app's service contracts would ever cover (consumables,
accessories, software-only products, and network/fleet controllers) -- that
filtering is a business judgment call, documented inline below; the model
names themselves are extracted verbatim from the saved source files, not
typed up from memory.

Run with: uv run python db/fetch_real_data.py
Writes:   db/data/instrument_catalog.csv  (Model, Category, SourceURL)
"""
import csv
import re
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
RAW_DIR = DATA_DIR / "raw_sources"

# (file, category, product names on that page excluded because they are
#  consumables, accessories, software-only products, or fleet controllers
#  rather than a standalone serviceable instrument)
PAGES = [
    ("tissue_processors.txt", "Tissue Processor", {
        "Tissue Processing Accessories and Consumables",
    }),
    ("microtomes.txt", "Microtome", {
        "Leica RM CoolClamp", "Microtomy Consumables",
        "HistoCore Slide Dryer", "HistoCore Water Bath M",
    }),
    ("cryostats.txt", "Cryostat", set()),
    ("stainers_coverslippers.txt", "Slide Stainer / Coverslipper", {
        "SPECTRA H&E Stains", "Optimized Staining Kits",
        "Create a complete solution with matching consumables",
    }),
    ("bond_ihc_ish.txt", "IHC/ISH Autostainer", {
        "BOND-ADVANCE", "BOND Rx ADVANCE",  # fleet/network controllers, not a standalone instrument
    }),
    ("digital_pathology_scanners.txt", "Digital Pathology Scanner", {
        "Aperio iQC DX Software", "CytoInsight GSL",  # software, not an instrument
    }),
]

rows = []
for filename, category, excluded in PAGES:
    path = RAW_DIR / filename
    text = path.read_text(encoding="utf-8")
    source_url = text.splitlines()[0].replace("SOURCE URL: ", "").strip()
    models = re.findall(r"^### (.+)$", text, flags=re.MULTILINE)
    for model in models:
        model = model.strip()
        if model in excluded:
            continue
        rows.append({"Model": model, "Category": category, "SourceURL": source_url})

print(f"Extracted {len(rows)} real Leica Biosystems instrument models")
for r in rows:
    print(f"  [{r['Category']}] {r['Model']}")

DATA_DIR.mkdir(exist_ok=True)
with open(DATA_DIR / "instrument_catalog.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["Model", "Category", "SourceURL"])
    w.writeheader()
    w.writerows(rows)
print(f"wrote {len(rows)} rows to {DATA_DIR / 'instrument_catalog.csv'}")
