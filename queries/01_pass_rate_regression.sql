-- name: pass_rate_regression
-- question: Which model and prompt version dropped at least 5 points versus its previous version or its best earlier version, by at least 2 standard errors?
WITH rates AS (
    SELECT model, prompt_version, CAST(SUBSTR(prompt_version, 2) AS INTEGER) AS vn,
           COUNT(*) AS runs, 1.0 * SUM(passed) / COUNT(*) AS rate
    FROM eval_results
    GROUP BY model, prompt_version
), ctx AS (
    SELECT r.model, r.prompt_version, r.vn, r.runs, r.rate,
           LAG(r.rate) OVER w AS prev_rate,
           LAG(r.runs) OVER w AS prev_runs,
           (SELECT b.rate FROM rates b WHERE b.model = r.model AND b.vn < r.vn
            ORDER BY b.rate DESC, b.vn LIMIT 1) AS best_rate,
           (SELECT b.runs FROM rates b WHERE b.model = r.model AND b.vn < r.vn
            ORDER BY b.rate DESC, b.vn LIMIT 1) AS best_runs
    FROM rates r
    WINDOW w AS (PARTITION BY r.model ORDER BY r.vn)
)
SELECT model, prompt_version, runs,
       ROUND(rate, 3) AS pass_rate,
       ROUND(prev_rate, 3) AS prev_pass_rate,
       ROUND(rate - prev_rate, 3) AS delta,
       ROUND(best_rate, 3) AS best_prior,
       CASE WHEN prev_rate IS NULL THEN 'baseline'
            WHEN rate - prev_rate <= -0.05 THEN
                 CASE WHEN prev_rate - rate >= 2.0 * diff_se(prev_rate, prev_runs, rate, runs)
                      THEN 'REGRESSION' ELSE 'INCONCLUSIVE' END
            WHEN rate - best_rate <= -0.05 THEN
                 CASE WHEN best_rate - rate >= 2.0 * diff_se(best_rate, best_runs, rate, runs)
                      THEN 'DRIFT' ELSE 'INCONCLUSIVE' END
            ELSE 'ok' END AS flag
FROM ctx
ORDER BY model, vn;
