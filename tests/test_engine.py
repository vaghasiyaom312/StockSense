import unittest
from datetime import date, timedelta

from stocksense.build import analyse
from stocksense.engine import Batch, reorder, replay, units_at_risk

D = date(2026, 1, 1)


def day(n):
    return D + timedelta(days=n)


class Rotation(unittest.TestCase):
    batches = [Batch("old", day(0), day(2), 10), Batch("new", day(1), day(9), 10)]

    def test_fifo_sells_the_old_batch_first(self):
        left, wasted, sold, missed = replay(self.batches, {day(i): 5 for i in range(4)}, "fifo")
        self.assertEqual((left, wasted, sold, missed), ([], 0, 20, 0))

    def test_lifo_lets_the_old_batch_expire(self):
        left, wasted, sold, missed = replay(self.batches, {day(i): 5 for i in range(4)}, "lifo")
        self.assertEqual((left, wasted, sold, missed), ([], 5, 15, 5))

    def test_batch_is_sellable_on_its_expiry_date(self):
        _, wasted, sold, _ = replay([Batch("a", day(0), day(1), 4)], {day(0): 0, day(1): 4}, "fifo")
        self.assertEqual((wasted, sold), (0, 4))

    def test_input_is_not_changed(self):
        replay(self.batches, {day(i): 5 for i in range(4)}, "fifo")
        self.assertEqual([b.units for b in self.batches], [10, 10])


class Risk(unittest.TestCase):
    def test_counts_units_that_cannot_sell_in_time(self):
        batches = [Batch("a", day(0), day(2), 10), Batch("b", day(0), day(4), 10)]
        self.assertEqual(units_at_risk(batches, 3, day(0)), {"a": 4, "b": 4})


class Reorder(unittest.TestCase):
    def test_no_order_while_stock_lasts(self):
        self.assertEqual(reorder(100, 5, 30, 6), 0)

    def test_rounds_up_to_full_cases(self):
        self.assertEqual(reorder(10, 5, 30, 6), 48)  # 11 days x 5 - 10 = 45

    def test_never_orders_past_the_shelf_life(self):
        self.assertEqual(reorder(0, 5, 6, 6), 30)


class SampleData(unittest.TestCase):
    def test_every_unit_is_accounted_for_and_fifo_wastes_less(self):
        result = analyse()  # stops with an error if the stock check fails
        waste = {r: sum(x["wasted_units"] for x in result["rotation"] if x["rule"] == r) for r in ("fifo", "lifo")}
        self.assertLess(waste["fifo"], waste["lifo"])


if __name__ == "__main__":
    unittest.main()
