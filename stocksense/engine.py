"""Stock rules: rotation, expiry risk and reordering. Plain functions, no database."""

import math
from dataclasses import dataclass
from datetime import date, timedelta


@dataclass
class Batch:
    batch_id: str
    received: date
    expiry: date
    units: int


def replay(deliveries, demand, rule):
    """Replay every day of one product.

    rule: "fifo" sells the oldest batch first, "lifo" the newest first.
    A batch can still be sold on its expiry date; it is thrown away the day after.
    Returns the batches left at the end, wasted units, sold units and missed units.
    """
    if rule not in ("fifo", "lifo"):
        raise ValueError(f"unknown rule: {rule}")
    arriving = {}
    for b in deliveries:
        arriving.setdefault(b.received, []).append(Batch(b.batch_id, b.received, b.expiry, b.units))
    shelf, wasted, sold, missed = [], 0, 0, 0
    for day in sorted(demand):
        wasted += sum(b.units for b in shelf if b.expiry < day)
        shelf = [b for b in shelf if b.expiry >= day] + arriving.pop(day, [])
        shelf.sort(key=lambda b: (b.received, b.expiry, b.batch_id), reverse=rule == "lifo")
        need = demand[day]
        for b in shelf:
            take = min(b.units, need)
            b.units -= take
            need -= take
            sold += take
        missed += need
        shelf = [b for b in shelf if b.units > 0]
    return shelf, wasted, sold, missed


def units_at_risk(batches, per_day, today):
    """Units that will not sell before they expire, at the current sales rate."""
    used, risk = 0.0, {}
    for b in sorted(batches, key=lambda b: b.expiry):
        days_left = max(0, (b.expiry - today).days)
        sellable = min(b.units, max(0.0, per_day * days_left - used))
        used += sellable
        risk[b.batch_id] = b.units - math.floor(sellable + 1e-9)
    return risk


def reorder(usable, per_day, shelf_life, case_size, lead_days=2, safety_days=2, review_days=7):
    """How many units to order now. Zero when the stock still lasts.

    Never orders more than can sell within the shelf life.
    """
    if per_day <= 0 or usable > per_day * (lead_days + safety_days):
        return 0
    cover = min(lead_days + safety_days + review_days, shelf_life)
    missing = per_day * cover - usable
    return max(0, math.ceil(missing / case_size - 1e-9)) * case_size


def period(start, days):
    return [start + timedelta(days=i) for i in range(days)]
