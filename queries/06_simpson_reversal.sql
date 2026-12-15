-- name: simpson_reversal
-- question: Does model B beat model A overall yet lose in every category because the category mix differs?
WITH by_cat AS (
    SELECT scenario, category,
           1.0 * SUM(CASE WHEN model = 'A' THEN passes END) / SUM(CASE WHEN model = 'A' THEN runs END) AS rate_a,
           1.0 * SUM(CASE WHEN model = 'B' THEN passes END) / SUM(CASE WHEN model = 'B' THEN runs END) AS rate_b
    FROM model_category_counts
    GROUP BY scenario, category
), overall AS (
    SELECT scenario, 'overall' AS category,
           1.0 * SUM(CASE WHEN model = 'A' THEN passes END) / SUM(CASE WHEN model = 'A' THEN runs END) AS rate_a,
           1.0 * SUM(CASE WHEN model = 'B' THEN passes END) / SUM(CASE WHEN model = 'B' THEN runs END) AS rate_b
    FROM model_category_counts
    GROUP BY scenario
), flagged AS (
    SELECT o.scenario,
           CASE WHEN o.rate_b > o.rate_a
                 AND NOT EXISTS (SELECT 1 FROM by_cat c
                                 WHERE c.scenario = o.scenario AND c.rate_b >= c.rate_a)
                THEN 1 ELSE 0 END AS reversal
    FROM overall o
), shown AS (
    SELECT scenario, category, rate_a, rate_b, 0 AS ord FROM overall
    UNION ALL
    SELECT scenario, category, rate_a, rate_b, 1 AS ord FROM by_cat
)
SELECT s.scenario, s.category AS level,
       ROUND(s.rate_a, 3) AS rate_a,
       ROUND(s.rate_b, 3) AS rate_b,
       ROUND(s.rate_b - s.rate_a, 3) AS b_minus_a,
       CASE WHEN s.ord = 0 THEN f.reversal END AS reversal
FROM shown s
JOIN flagged f ON f.scenario = s.scenario
ORDER BY s.scenario, s.ord, s.category;
