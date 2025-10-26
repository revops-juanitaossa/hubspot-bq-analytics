-- Weighted revenue by expected close year
SELECT
  EXTRACT(YEAR FROM expected_close_date) AS close_year,
  SUM(weighted_amount) AS weighted_revenue
FROM `{{PROJECT}}.{{DATASET}}.deals`
GROUP BY close_year
ORDER BY close_year;
