-- name: latency_p95
-- question: What is each model's p95 latency (nearest rank) in milliseconds?
WITH ranked AS (
    SELECT model, latency_ms,
           ROW_NUMBER() OVER (PARTITION BY model ORDER BY latency_ms) AS rn,
           COUNT(*) OVER (PARTITION BY model) AS n
    FROM eval_results
)
SELECT model, n AS runs, latency_ms AS p95_ms
FROM ranked
WHERE rn = (n * 95 + 99) / 100
ORDER BY p95_ms DESC, model;
