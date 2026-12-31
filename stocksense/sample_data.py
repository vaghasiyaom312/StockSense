"""Creates the sample data set. All products and numbers are invented.

The random seed is fixed, so everyone who runs this gets the same files.
"""

import csv
import math
import random
from datetime import date, timedelta
from pathlib import Path

DAYS = 90
AS_OF = date(2026, 12, 30)  # last day in the data
SEED = 7

# sku, name, category, shelf life (days), unit cost (EUR), average sales per day, case size, days between deliveries
PRODUCTS = [
    ("DA-01", "Whole milk 1 l", "Dairy", 12, 0.89, 26, 12, 3),
    ("DA-02", "Natural yoghurt 500 g", "Dairy", 21, 0.95, 14, 6, 5),
    ("DA-03", "Butter 250 g", "Dairy", 45, 1.79, 11, 10, 7),
    ("DA-04", "Gouda slices 200 g", "Dairy", 30, 1.65, 9, 8, 7),
    ("DA-05", "Fresh cream 200 ml", "Dairy", 14, 0.79, 7, 6, 5),
    ("PR-01", "Tomatoes 500 g", "Produce", 7, 1.35, 18, 8, 2),
    ("PR-02", "Baby spinach 125 g", "Produce", 6, 1.29, 8, 6, 2),
    ("PR-03", "Bananas 1 kg", "Produce", 7, 1.15, 22, 10, 2),
    ("PR-04", "Carrots 1 kg", "Produce", 18, 0.85, 10, 10, 5),
    ("PR-05", "Mushrooms 250 g", "Produce", 6, 1.45, 7, 6, 2),
    ("BA-01", "Toast bread 500 g", "Bakery", 9, 1.05, 15, 8, 3),
    ("BA-02", "Wholegrain rolls 6 pack", "Bakery", 6, 1.55, 9, 6, 2),
    ("BA-03", "Tortilla wraps 8 pack", "Bakery", 60, 1.49, 5, 10, 14),
    ("CH-01", "Chicken breast 400 g", "Chilled", 7, 4.10, 9, 6, 2),
    ("CH-02", "Hummus 200 g", "Chilled", 24, 1.35, 8, 6, 5),
    ("CH-03", "Fresh pasta 400 g", "Chilled", 28, 1.69, 6, 8, 7),
    ("CH-04", "Tofu 200 g", "Chilled", 32, 1.25, 4, 8, 10),
    ("DR-01", "Orange juice 1 l", "Drinks", 40, 1.59, 12, 6, 7),
    ("DR-02", "Oat drink 1 l", "Drinks", 180, 1.19, 13, 6, 10),
    ("DR-03", "Sparkling water 6 x 1.5 l", "Drinks", 365, 1.95, 16, 8, 7),
    ("PA-01", "Spaghetti 500 g", "Pantry", 540, 0.79, 10, 12, 14),
    ("PA-02", "Chopped tomatoes 400 g", "Pantry", 720, 0.69, 12, 12, 14),
    ("PA-03", "Basmati rice 1 kg", "Pantry", 540, 1.99, 5, 8, 21),
    ("PA-04", "Quinoa 400 g", "Pantry", 365, 2.89, 1, 8, 30),
]

WEEKDAY = [0.90, 0.88, 0.95, 1.00, 1.20, 1.35, 0.72]  # Monday to Sunday


def poisson(rng, mean):
    limit, k, p = math.exp(-mean), 0, 1.0
    while p > limit:
        k += 1
        p *= rng.random()
    return k - 1


def generate(folder: Path):
    rng = random.Random(SEED)
    start = AS_OF - timedelta(days=DAYS - 1)
    demand_rows, delivery_rows = [], []
    for sku, _name, _cat, shelf, _cost, mean, case, interval in PRODUCTS:
        for i in range(DAYS):
            day = start + timedelta(days=i)
            demand_rows.append((day.isoformat(), sku, poisson(rng, mean * WEEKDAY[day.weekday()])))
        # Deliveries cover the days until the next one, with typical over- and under-ordering.
        offset = rng.randrange(interval)
        for n, i in enumerate(range(-offset, DAYS, interval)):
            received = start + timedelta(days=max(i, 0))
            cover = interval + (2 if n == 0 else 0)
            quantity = max(1, round(mean * cover * rng.uniform(0.82, 1.24) / case)) * case
            expiry = received + timedelta(days=max(2, shelf - rng.randint(0, max(1, shelf // 6))))
            delivery_rows.append((f"{sku}-{n + 1:03d}", sku, received.isoformat(), expiry.isoformat(), quantity))

    folder.mkdir(parents=True, exist_ok=True)
    tables = {
        "products.csv": (("sku", "name", "category", "shelf_life_days", "unit_cost", "case_size"),
                         [(p[0], p[1], p[2], p[3], p[4], p[6]) for p in PRODUCTS]),
        "demand.csv": (("day", "sku", "units"), demand_rows),
        "deliveries.csv": (("batch_id", "sku", "received", "expiry", "units"), delivery_rows),
    }
    for name, (header, rows) in tables.items():
        with open(folder / name, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(header)
            writer.writerows(rows)
