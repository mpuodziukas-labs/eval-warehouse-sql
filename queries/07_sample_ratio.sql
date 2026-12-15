-- name: sample_ratio
-- question: Does the observed arm split match the planned 50/50 split, or is the assignment broken (p < 0.001)?
WITH counts AS (
    SELECT experiment,
           SUM(arm = 'A') AS n_a,
           SUM(arm = 'B') AS n_b
    FROM ab_assignments
    GROUP BY experiment
), expected AS (
    SELECT experiment, n_a, n_b,
           (n_a + n_b) * 0.5 AS exp_a,
           (n_a + n_b) * (1 - 0.5) AS exp_b
    FROM counts
), stat AS (
    SELECT experiment, n_a, n_b,
           (n_a - exp_a) * (n_a - exp_a) / exp_a + (n_b - exp_b) * (n_b - exp_b) / exp_b AS chi_sq
    FROM expected
)
SELECT experiment, n_a, n_b,
       ROUND(chi_sq, 3) AS chi_sq,
       chi2_p(chi_sq) AS p_value,
       CASE WHEN chi2_p(chi_sq) < 0.001 THEN 'SRM' ELSE 'ok' END AS flag
FROM stat
ORDER BY experiment;
