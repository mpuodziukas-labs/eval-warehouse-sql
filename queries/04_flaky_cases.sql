-- name: flaky_cases
-- question: Which cases both pass and fail on the same model and prompt version? Closest to a coin flip first, top 10.
SELECT model, prompt_version, case_id, COUNT(*) AS runs, SUM(passed) AS passes
FROM eval_results
GROUP BY model, prompt_version, case_id
HAVING SUM(passed) > 0 AND SUM(passed) < COUNT(*)
ORDER BY ABS(1.0 * SUM(passed) / COUNT(*) - 0.5), model, prompt_version, case_id
LIMIT 10;
