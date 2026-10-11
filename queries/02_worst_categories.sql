-- name: worst_categories
-- question: Which task categories fail most often across every model and version?
SELECT category, COUNT(*) AS runs, ROUND(1.0 * SUM(passed) / COUNT(*), 3) AS pass_rate
FROM eval_results
GROUP BY category
ORDER BY pass_rate ASC, category
LIMIT 5;
