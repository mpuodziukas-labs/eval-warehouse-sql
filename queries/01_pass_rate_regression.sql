-- name: pass_rate_regression
-- question: Which model and prompt version dropped at least 5 points of pass rate versus its previous version?
WITH rates AS (
    SELECT model, prompt_version, COUNT(*) AS runs,
           1.0 * SUM(passed) / COUNT(*) AS rate
    FROM eval_results
    GROUP BY model, prompt_version
), lagged AS (
    SELECT model, prompt_version, runs, rate,
           LAG(rate) OVER (PARTITION BY model ORDER BY CAST(SUBSTR(prompt_version, 2) AS INTEGER)) AS prev_rate
    FROM rates
)
SELECT model, prompt_version, runs,
       ROUND(rate, 3) AS pass_rate,
       ROUND(prev_rate, 3) AS prev_pass_rate,
       ROUND(rate - prev_rate, 3) AS delta,
       CASE WHEN prev_rate IS NULL THEN 'baseline'
            WHEN rate - prev_rate <= -0.05 THEN 'REGRESSION'
            ELSE 'ok' END AS flag
FROM lagged
ORDER BY model, CAST(SUBSTR(prompt_version, 2) AS INTEGER);
