-- name: weekly_trend
-- question: How does the overall pass rate move week over week?
WITH weekly AS (
    SELECT strftime('%Y-W%W', run_date) AS week, COUNT(*) AS runs,
           1.0 * SUM(passed) / COUNT(*) AS rate
    FROM eval_results
    GROUP BY week
)
SELECT week, runs, ROUND(rate, 3) AS pass_rate,
       ROUND(rate - LAG(rate) OVER (ORDER BY week), 3) AS wow_delta
FROM weekly
ORDER BY week;
