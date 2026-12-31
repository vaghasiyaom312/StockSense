"""Loads the CSV files into SQLite, runs the analysis and writes the dashboard data."""

import csv
import json
import sqlite3
from datetime import date
from pathlib import Path

from .engine import Batch, reorder, replay, units_at_risk

ROOT = Path(__file__).resolve().parent.parent


def load(db, table, path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = csv.reader(f)
        header = next(rows)
        marks = ", ".join("?" for _ in header)
        db.executemany(f"INSERT INTO {table} ({', '.join(header)}) VALUES ({marks})", rows)


def query(db, name):
    return [dict(r) for r in db.execute((ROOT / "sql" / f"{name}.sql").read_text(encoding="utf-8"))]


def analyse(data=ROOT / "data"):
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript((ROOT / "sql" / "schema.sql").read_text(encoding="utf-8"))
    for table in ("products", "demand", "deliveries"):
        load(db, table, data / f"{table}.csv")

    today = date.fromisoformat(db.execute("SELECT MAX(day) FROM demand").fetchone()[0])
    series = {}
    for (sku,) in db.execute("SELECT sku FROM products ORDER BY sku").fetchall():
        demand = {date.fromisoformat(d): u for d, u in db.execute("SELECT day, units FROM demand WHERE sku = ?", (sku,))}
        batches = [Batch(b, date.fromisoformat(r), date.fromisoformat(e), u) for b, r, e, u in
                   db.execute("SELECT batch_id, received, expiry, units FROM deliveries WHERE sku = ?", (sku,))]
        series[sku] = [demand[d] for d in sorted(demand)]
        for rule in ("fifo", "lifo"):
            left, wasted, sold, missed = replay(batches, demand, rule)
            db.execute("INSERT INTO rotation VALUES (?, ?, ?, ?, ?)", (sku, rule, wasted, sold, missed))
            if rule == "fifo":
                risk = units_at_risk(left, sum(series[sku][-28:]) / 28, today)
                db.executemany("INSERT INTO stock VALUES (?, ?, ?)", [(b.batch_id, b.units, risk[b.batch_id]) for b in left])

    problems = query(db, "stock_check")
    if problems:
        raise SystemExit(f"Stock does not add up: {problems}")

    products = query(db, "products_overview")
    for p in products:
        p["sales"] = series[p["sku"]]
        p["order"] = reorder(p["units"] - p["at_risk"], p["per_day"], p["shelf_life_days"], p["case_size"])
    return {
        "as_of": today.isoformat(),
        "days": len(next(iter(series.values()))),
        "products": products,
        "expiry": query(db, "expiry_buckets"),
        "rotation": query(db, "rotation"),
    }


def write(result):
    # A script file instead of JSON, so the dashboard also opens by double-click.
    text = "window.STOCKSENSE = " + json.dumps(result, separators=(",", ":")) + ";\n"
    (ROOT / "dashboard" / "data.js").write_text(text, encoding="utf-8")
    with open(ROOT / "reports" / "reorder.csv", "w", newline="", encoding="utf-8") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(("sku", "name", "units_on_hand", "units_at_risk", "days_of_cover", "order_units", "order_value_eur"))
        for p in result["products"]:
            if p["order"]:
                out.writerow((p["sku"], p["name"], p["units"], p["at_risk"], p["days_of_cover"], p["order"], f"{p['order'] * p['unit_cost']:.2f}"))
