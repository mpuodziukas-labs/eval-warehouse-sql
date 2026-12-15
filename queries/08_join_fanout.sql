-- name: join_fanout
-- question: Does joining runs to their annotations change the pass rate because one run matches several annotation rows?
WITH no_join AS (
    SELECT 'no_join' AS variant, COUNT(*) AS rows_before, COUNT(*) AS rows_after,
           1.0 * SUM(passed) / COUNT(*) AS rate
    FROM fanout_runs
), fanout AS (
    SELECT 'fanout_join' AS variant,
           (SELECT COUNT(*) FROM fanout_runs) AS rows_before,
           COUNT(*) AS rows_after,
           1.0 * SUM(r.passed) / COUNT(*) AS rate
    FROM fanout_runs r
    JOIN fanout_annotations a ON a.run_id = r.run_id
), preagg AS (
    SELECT 'preaggregated_join' AS variant,
           (SELECT COUNT(*) FROM fanout_runs) AS rows_before,
           COUNT(*) AS rows_after,
           1.0 * SUM(r.passed) / COUNT(*) AS rate
    FROM fanout_runs r
    JOIN (SELECT run_id, COUNT(*) AS n_annotations FROM fanout_annotations GROUP BY run_id) a
      ON a.run_id = r.run_id
), allv AS (
    SELECT * FROM no_join UNION ALL SELECT * FROM fanout UNION ALL SELECT * FROM preagg
)
SELECT variant, rows_before, rows_after,
       ROUND(rate, 3) AS pass_rate,
       CASE WHEN rows_after <> rows_before THEN 'FANOUT' ELSE 'ok' END AS guard
FROM allv
ORDER BY variant;
