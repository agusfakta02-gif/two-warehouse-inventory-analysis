"""Generate SIMULATED data for a two-warehouse distributor. No real company data is used."""
import csv
import random
from pathlib import Path

random.seed(42)
OUT = Path(__file__).parent / "data"
OUT.mkdir(exist_ok=True)

MONTHS = [f"2025-{m:02d}" for m in range(12, 13)] + [f"2026-{m:02d}" for m in range(1, 12)]

# category: (items, unit cost range in IDR, margin range, typical monthly units, peak months)
CATEGORIES = {
    "Writing": (["Ballpoint Pen Black", "Ballpoint Pen Blue", "Gel Pen 0.5", "Pencil 2B", "Mechanical Pencil",
                 "Whiteboard Marker", "Permanent Marker", "Highlighter Set"], (12000, 45000), (.15, .25), 420, ("06", "07")),
    "Paper": (["Notebook 38 Sheets", "Notebook 58 Sheets", "Copy Paper A4", "Copy Paper F4", "Sticky Notes",
               "Drawing Book A4", "Envelope Pack", "Index Cards"], (15000, 52000), (.06, .12), 500, ("06", "07")),
    "School": (["Pencil Case Basic", "Pencil Case Premium", "Ruler 30 cm", "Geometry Set", "Eraser Box",
                "Sharpener Box", "Crayon 12 Colors", "Crayon 24 Colors"], (10000, 65000), (.18, .30), 260, ("06", "07")),
    "Office": (["Stapler Small", "Stapler Large", "Staples Box", "Binder Clip Box", "Lever Arch File",
                "Document Folder", "Calculator 12 Digit", "Paper Cutter"], (14000, 95000), (.15, .25), 190, ("01",)),
    "Adhesive": (["Clear Tape", "Packing Tape", "Double Tape", "Glue Stick", "Liquid Glue",
                  "Super Glue"], (9000, 60000), (.15, .22), 340, ("03", "11")),
    "Household": (["Refillable Lighter", "Battery AA", "Battery AAA", "LED Bulb 9W", "Extension Cord",
                   "Cutter Knife", "Scissors", "Flashlight"], (15000, 85000), (.12, .20), 310, ("03",)),
    "Gift": (["Gift Wrap Roll", "Gift Bag Small", "Gift Bag Large", "Greeting Card", "Ribbon Pack",
              "Photo Frame"], (8000, 40000), (.22, .35), 130, ("12", "02")),
}

products, sales, stock = [], [], []
n = 0
for category, (names, cost_rng, margin_rng, typical, peaks) in CATEGORIES.items():
    for name in names:
        n += 1
        sku = f"SKU-{n:03d}"
        cost = round(random.uniform(*cost_rng) / 500) * 500
        price = round(cost / (1 - random.uniform(*margin_rng)) / 500) * 500
        products.append((sku, name, category, cost, price))
        base = typical * random.lognormvariate(-.25, .85)
        trend = random.choice([-.05, -.02, 0, 0, .01, .03])
        wh_a_share = random.uniform(.45, .75)
        # Some items were over-ordered into one warehouse while the other ran thin.
        pattern = random.choices(["balanced", "over", "a_heavy", "b_heavy", "thin"], [40, 20, 15, 12, 13])[0]
        for wh, share in (("WH-A", wh_a_share), ("WH-B", 1 - wh_a_share)):
            units = []
            for i, month in enumerate(MONTHS):
                season = 1.5 if month[-2:] in peaks else 1
                q = max(0, round(base * share * (1 + trend) ** i * season * random.gauss(1, .13)))
                units.append(q)
                sales.append((month, sku, wh, q))
            cover = {
                "balanced": random.uniform(.8, 2.0),
                "over": random.uniform(2.4, 6),
                "a_heavy": random.uniform(3, 6) if wh == "WH-A" else random.uniform(.1, .45),
                "b_heavy": random.uniform(3, 6) if wh == "WH-B" else random.uniform(.1, .45),
                "thin": random.uniform(.1, .7),
            }[pattern]
            stock.append((sku, wh, round(sum(units[-3:]) / 3 * cover)))


def write(name, header, rows):
    with open(OUT / name, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


write("products.csv", ["sku", "product_name", "category", "unit_cost", "unit_price"], products)
write("monthly_sales.csv", ["month", "sku", "warehouse", "units_sold"], sales)
write("stock_on_hand.csv", ["sku", "warehouse", "units_on_hand"], stock)
print(len(products), "products,", len(sales), "sales rows,", len(stock), "stock rows")
