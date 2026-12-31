-- Stock value by category and by days left until expiry.
WITH last_day AS (SELECT MAX(day) AS day FROM demand),
batches AS (
  SELECT p.category, s.units, s.units * p.unit_cost AS value,
         CAST(JULIANDAY(dl.expiry) - JULIANDAY(last_day.day) AS INTEGER) AS days_left
  FROM stock s
  JOIN deliveries dl USING (batch_id)
  JOIN products p USING (sku), last_day
)
SELECT
  category,
  CASE
    WHEN days_left <= 3 THEN '0-3'
    WHEN days_left <= 7 THEN '4-7'
    WHEN days_left <= 14 THEN '8-14'
    WHEN days_left <= 30 THEN '15-30'
    ELSE '31+'
  END AS bucket,
  SUM(units) AS units,
  ROUND(SUM(value), 2) AS value
FROM batches
GROUP BY category, bucket;
