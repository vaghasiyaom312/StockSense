-- Waste under both rotation rules, by category.
SELECT p.category, r.rule,
       SUM(r.wasted) AS wasted_units,
       ROUND(SUM(r.wasted * p.unit_cost), 2) AS wasted_value,
       SUM(r.sold) AS sold_units,
       SUM(r.missed) AS missed_units
FROM rotation r
JOIN products p USING (sku)
GROUP BY p.category, r.rule
ORDER BY p.category, r.rule;
