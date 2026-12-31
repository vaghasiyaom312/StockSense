-- One row per product: sales rate over the last 28 days, stock, expiry risk and days of cover.
WITH last_day AS (SELECT MAX(day) AS day FROM demand),
rate AS (
  SELECT d.sku, SUM(d.units) / 28.0 AS per_day
  FROM demand d, last_day
  WHERE d.day > DATE(last_day.day, '-28 days')
  GROUP BY d.sku
),
on_hand AS (
  SELECT dl.sku, SUM(s.units) AS units, SUM(s.at_risk) AS at_risk, MIN(dl.expiry) AS next_expiry
  FROM stock s
  JOIN deliveries dl USING (batch_id)
  GROUP BY dl.sku
)
SELECT
  p.sku, p.name, p.category, p.shelf_life_days, p.unit_cost, p.case_size,
  ROUND(r.per_day, 4) AS per_day,
  COALESCE(o.units, 0) AS units,
  COALESCE(o.at_risk, 0) AS at_risk,
  o.next_expiry,
  ROUND(COALESCE(o.units, 0) / NULLIF(r.per_day, 0), 1) AS days_of_cover
FROM products p
JOIN rate r USING (sku)
LEFT JOIN on_hand o USING (sku)
ORDER BY p.sku;
