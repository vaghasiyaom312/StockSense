-- Reconciliation: delivered = sold + wasted + on hand. Returns only products that do not add up.
SELECT p.sku,
       (SELECT SUM(units) FROM deliveries d WHERE d.sku = p.sku) AS delivered,
       r.sold + r.wasted + COALESCE((SELECT SUM(s.units) FROM stock s JOIN deliveries d USING (batch_id) WHERE d.sku = p.sku), 0) AS accounted_for
FROM products p
JOIN rotation r ON r.sku = p.sku AND r.rule = 'fifo'
WHERE delivered <> accounted_for;
