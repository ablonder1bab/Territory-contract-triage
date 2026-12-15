"""
make_data.py — generates synthetic CSV data for the Territory Contract Triage app.

Everything this script writes is SYNTHETIC (fictional customers/contacts,
made-up serial numbers, generated contract dates and notes) -- it only
mirrors the shape of a real service-contract report. The one real-data
table, Instrument_Catalog, is produced separately by fetch_real_data.py
from Leica Biosystems' own public product pages.

Run with: uv run python db/make_data.py  (run fetch_real_data.py first)
Writes CSVs into db/data/: price_list.csv, customers.csv, contacts.csv,
instruments.csv, contracts.csv
"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(42)

AS_OF = date(2026, 12, 13)
DATA_DIR = Path(__file__).parent / "data"
DATA_DIR.mkdir(exist_ok=True)

# ---------------------------------------------------------- 1. Price_List
# Synthetic tier pricing built on top of the real instrument/category list
# in instrument_catalog.csv. Anchored loosely to one real data point: a real
# Leica "Quotation For Service Agreement" showing a CM1860-family cryostat
# SILVER tier at $3,976.17/year. All dollar figures here are illustrative,
# not real Leica price-book numbers.
CATEGORY_BASE = {
    "Tissue Processor": 7200,
    "Microtome": 2600,
    "Cryostat": 3950,
    "Slide Stainer / Coverslipper": 3200,
    "IHC/ISH Autostainer": 6500,
    "Digital Pathology Scanner": 11000,
}
TIER_MULT = {"Bronze": 0.68, "Silver": 1.00, "Gold": 1.35}
TIER_INCLUDES = {
    "Bronze": "Includes all repair parts, labor, and travel. Phone/email technical support. Standard scheduling. No included planned maintenance visit.",
    "Silver": "Includes all repair parts, labor, and travel + 1 PM (Preventative Maintenance) visit per agreement year. Technical support phone/email/web. Priority service scheduling. Reliability updates.",
    "Gold":   "Includes all repair parts, labor, and travel + 2 PM (Preventative Maintenance) visits per agreement year. Technical support phone/email/web. Expedited priority scheduling with next-business-day onsite target. Reliability updates. Loaner unit guarantee (subject to availability).",
}
PERIODS = [(date(2026, 1, 1), date(2026, 12, 31)), (date(2027, 1, 1), date(2027, 12, 31))]

with open(DATA_DIR / "instrument_catalog.csv", newline="", encoding="utf-8") as f:
    catalog = list(csv.DictReader(f))

price_list = []
price_id = 1
for row in catalog:
    base = CATEGORY_BASE[row["Category"]]
    jitter = random.uniform(0.92, 1.08)
    for tier in ["Bronze", "Silver", "Gold"]:
        sales_price_y1 = round(base * jitter * TIER_MULT[tier], -1)
        margin_pct = round(random.uniform(0.42, 0.56), 3)
        for i, (vf, vt) in enumerate(PERIODS):
            escalation = 1.0 if i == 0 else round(random.uniform(1.03, 1.06), 3)
            sales_price = round(sales_price_y1 * escalation, -1)
            cost = round(sales_price * (1 - margin_pct), 2)
            new_price = round(sales_price * round(random.uniform(1.03, 1.06), 3), -1) if i == len(PERIODS) - 1 else ""
            price_list.append({
                "PriceID": price_id,
                "Model": row["Model"],
                "Tier": tier,
                "TierIncludes": TIER_INCLUDES[tier],
                "Currency": "USD",
                "Cost": f"{cost:.2f}",
                "SalesPrice": f"{sales_price:.2f}",
                "MarginPct": f"{margin_pct:.3f}",
                "ValidFrom": vf.isoformat(),
                "ValidTo": vt.isoformat(),
                "NewPrice": new_price,
            })
            price_id += 1

# ------------------------------------------------------------ 2. Customers
CITY_STATE = [
    ("Riverbend", "OH"), ("Lakeview", "MI"), ("Maple Grove", "MN"), ("Cedar Falls", "IA"),
    ("Fairview", "PA"), ("Westfield", "NJ"), ("Brookhaven", "GA"), ("Oakdale", "CA"),
    ("Silver Creek", "CO"), ("Hilltop", "TX"), ("Pine Ridge", "WI"), ("Summit", "NC"),
    ("Clearwater", "FL"), ("Eastgate", "VA"), ("Northfield", "IL"), ("Harborview", "MA"),
    ("Red Rock", "AZ"), ("Blue Springs", "MO"), ("Greenfield", "IN"), ("Stonebridge", "TN"),
    ("Millbrook", "NY"), ("Ashford", "CT"), ("Dunmore", "WA"), ("Castleton", "OR"),
]
ACCOUNT_TYPES = ["Regional Med Ctr", "Pathology Assoc", "Reference Lab", "Health System Lab", "Diagnostics Ctr"]

customers = []
for i, (city, state) in enumerate(CITY_STATE, start=1):
    account_type = random.choice(ACCOUNT_TYPES)
    customers.append({
        "CustomerID": i,
        "CustomerName": f"{city.upper()} {account_type.upper()}",
        "City": city,
        "State": state,
    })

# -------------------------------------------------------------- 3. Contacts
FIRST_NAMES = ["Alan", "Nina", "Omar", "Rachel", "Victor", "Grace", "Samuel", "Teresa",
               "Maria", "James", "Linda", "Kevin", "Patricia", "Brian", "Angela", "Derek"]
LAST_NAMES = ["Kessler", "Park", "Haddad", "Stein", "Diaz", "Liu", "Oduya", "Novak",
              "Reyes", "Whitfield", "Chandler", "Ibarra", "Donovan", "Okafor", "Lindqvist", "Marsh"]
TITLES = ["Lab Manager", "Pathology Director", "Purchasing Coordinator", "Lab Supervisor", "Practice Administrator"]

contacts = []
contact_id = 1
for customer in customers:
    for _ in range(random.choice([1, 1, 2])):
        first, last = random.choice(FIRST_NAMES), random.choice(LAST_NAMES)
        contacts.append({
            "ContactID": contact_id,
            "CustomerID": customer["CustomerID"],
            "FirstName": first,
            "LastName": last,
            "Title": random.choice(TITLES),
            "Email": f"{first.lower()}.{last.lower()}@{customer['CustomerName'].split()[0].lower()}labs.example",
            "Phone": f"{random.randint(200, 999)}-555-{random.randint(1000, 9999)}",
        })
        contact_id += 1

# ----------------------------------------------------------- 4. Instruments
models = [row["Model"] for row in catalog]
instruments = []
instrument_id = 1
for customer in customers:
    for _ in range(random.choice([1, 1, 2, 2, 3])):
        model = random.choice(models)
        install_date = AS_OF - timedelta(days=random.randint(60, 2200))
        instruments.append({
            "InstrumentID": instrument_id,
            "CustomerID": customer["CustomerID"],
            "Model": model,
            "SerialNumber": f"{random.randint(1000, 9999)}-{random.randint(100, 999)}",
            "InstallDate": install_date.isoformat(),
        })
        instrument_id += 1

# ------------------------------------------------------------- 5. Contracts
NOTES_EXPIRING = [
    "Budget confirmed for next fiscal year; lab director is the approver. Ready to renew once quote is sent.",
    "Multiple units at this site are on separate contracts -- good candidate to consolidate onto one renewal.",
    "Contact on file may be outdated; confirm current lab manager before sending the renewal quote.",
    "Customer mentioned they are evaluating a competitor service plan; renew promptly to retain.",
    "Renewal likely but customer wants Gold-tier pricing compared against current Silver coverage.",
]
NOTES_LAPSED = [
    "Contract lapsed; customer has not responded to the last two outreach attempts.",
    "Customer called in to cancel before lapse and requested a credit for the unused term -- flagged for billing follow-up.",
    "Lapsed during a budget freeze; lab manager said to check back next quarter.",
    "Instrument still in active use per last service call; strong win-back candidate.",
    "Contact info on file is outdated -- phone number no longer in service, email bounced.",
]
NOTES_NEW_BUSINESS = [
    "Instrument purchased under capital budget; currently off contract -- reach out before the warranty window closes.",
    "No service agreement on file; customer has called for time-and-materials repairs twice this year.",
    "New install, no coverage yet. Lab manager open to a call to discuss options.",
    "Off-contract for over a year; multiple units at this site could be bundled into one new agreement.",
    "Customer requested a quote for service coverage after a recent unplanned repair.",
]

contracts = []
contract_id = 1
for instrument in instruments:
    roll = random.random()
    if roll < 0.35:
        # Expiring Soon: contract ends within the next 1-90 days
        tier = random.choice(["Bronze", "Silver", "Gold"])
        end = AS_OF + timedelta(days=random.randint(1, 90))
        start = end - timedelta(days=365)
        notes = random.choice(NOTES_EXPIRING)
    elif roll < 0.68:
        # Lapsed: contract already ended, not renewed
        tier = random.choice(["Bronze", "Silver", "Gold"])
        end = AS_OF - timedelta(days=random.randint(1, 400))
        start = end - timedelta(days=365)
        notes = random.choice(NOTES_LAPSED)
    else:
        # New Business: never under contract
        tier = ""
        start = ""
        end = ""
        notes = random.choice(NOTES_NEW_BUSINESS)

    contracts.append({
        "ContractID": contract_id,
        "InstrumentID": instrument["InstrumentID"],
        "CustomerID": instrument["CustomerID"],
        "Tier": tier,
        "ContractStart": start.isoformat() if start else "",
        "ContractEnd": end.isoformat() if end else "",
        "Notes": notes,
    })
    contract_id += 1

# --------------------------------------------------------------------- write
def write_csv(filename, rows, fieldnames):
    path = DATA_DIR / filename
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(rows)} rows to {path}")

write_csv("price_list.csv", price_list,
          ["PriceID", "Model", "Tier", "TierIncludes", "Currency", "Cost", "SalesPrice", "MarginPct", "ValidFrom", "ValidTo", "NewPrice"])
write_csv("customers.csv", customers, ["CustomerID", "CustomerName", "City", "State"])
write_csv("contacts.csv", contacts, ["ContactID", "CustomerID", "FirstName", "LastName", "Title", "Email", "Phone"])
write_csv("instruments.csv", instruments, ["InstrumentID", "CustomerID", "Model", "SerialNumber", "InstallDate"])
write_csv("contracts.csv", contracts, ["ContractID", "InstrumentID", "CustomerID", "Tier", "ContractStart", "ContractEnd", "Notes"])

stage_counts = {"Expiring Soon": 0, "Lapsed": 0, "New Business": 0}
for c in contracts:
    if c["Tier"] == "":
        stage_counts["New Business"] += 1
    elif c["ContractEnd"] and date.fromisoformat(c["ContractEnd"]) < AS_OF:
        stage_counts["Lapsed"] += 1
    else:
        stage_counts["Expiring Soon"] += 1
print("Stage distribution:", stage_counts)
