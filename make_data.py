"""Generate a realistic (fictional) e-commerce orders file for the demo: 12 months, ~7,000 orders."""
from datetime import date, timedelta
from pathlib import Path
import random

import pandas as pd

random.seed(42)
CITIES = [("Karachi", .30), ("Lahore", .28), ("Islamabad", .12), ("Rawalpindi", .08), ("Faisalabad", .07),
          ("Multan", .05), ("Peshawar", .05), ("Hyderabad", .05)]
CHANNELS = [("Website", .45), ("Instagram", .25), ("Daraz", .20), ("WhatsApp", .10)]
PRODUCTS = {  # category: [(product, price)]
    "Unstitched Lawn": [("Embroidered Lawn 3pc", 5490), ("Printed Lawn 2pc", 3290), ("Chikankari Lawn 3pc", 6990)],
    "Ready to Wear": [("Kurta Classic", 2990), ("Co-ord Set", 4490), ("Printed Shirt", 2490)],
    "Winter": [("Khaddar 3pc", 5990), ("Shawl Pashmina", 7990), ("Velvet Suit", 9990)],
    "Menswear": [("Cotton Kameez Shalwar", 4990), ("Waistcoat", 6490), ("Kurta Men", 3490)],
    "Accessories": [("Dupatta Chiffon", 1490), ("Clutch Bag", 2290), ("Earrings Set", 990)],
}
START = date(2025, 12, 1)


def pick(pairs):
    return random.choices([p for p, _ in pairs], [w for _, w in pairs])[0]


def season_weight(d: date, cat: str) -> float:
    m = d.month
    w = 1.0
    if cat == "Unstitched Lawn":
        w *= 2.2 if m in (3, 4, 5) else 0.6 if m in (11, 12, 1) else 1
    if cat == "Winter":
        w *= 2.5 if m in (11, 12, 1) else 0.2 if m in (5, 6, 7, 8) else 0.7
    if d >= date(2026, 3, 5) and d <= date(2026, 3, 20):  # Eid ul Fitr 2026 rush
        w *= 2.0
    if d >= date(2026, 5, 15) and d <= date(2026, 5, 27):  # Eid ul Adha 2026
        w *= 1.5
    return w


rows, oid = [], 100000
for day in range(365):
    d = START + timedelta(days=day)
    base = 14 + 4 * (d.weekday() >= 5) + day * 0.015  # weekend bump, slow growth
    for cat, items in PRODUCTS.items():
        n = int(random.gauss(base / 5 * season_weight(d, cat), 1.5))
        for _ in range(max(0, n)):
            oid += 1
            product, price = random.choice(items)
            qty = random.choices([1, 2, 3], [.8, .16, .04])[0]
            discount = random.choices([0, .1, .2, .3], [.6, .2, .15, .05])[0]
            channel = pick(CHANNELS)
            payment = "COD" if random.random() < (.75 if channel != "Website" else .55) else random.choice(["Card", "Bank transfer", "JazzCash"])
            status = random.choices(["Delivered", "Returned", "Cancelled"], [.86, .08 + (.04 if payment == "COD" else 0), .06])[0]
            rows.append({"order_id": f"NA-{oid}", "order_date": d, "city": pick(CITIES), "channel": channel,
                         "category": cat, "product": product, "qty": qty, "unit_price": price,
                         "discount": discount, "revenue": round(qty * price * (1 - discount)), "payment": payment,
                         "status": status})

df = pd.DataFrame(rows)
out = Path(__file__).parent / "data" / "orders.csv"
df.to_csv(out, index=False)
print(f"{len(df):,} orders, revenue Rs {df.revenue.sum():,} -> {out}")
