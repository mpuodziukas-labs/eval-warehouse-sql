-- name: judge_corrected
-- question: What is the judge's pass rate after correcting for its measured sensitivity and specificity?
WITH cal AS (
    SELECT COALESCE(SUM(human_label = 1), 0) AS n_pos,
           COALESCE(SUM(human_label = 0), 0) AS n_neg,
           1.0 * SUM(human_label = 1 AND judge_label = 1) / NULLIF(SUM(human_label = 1), 0) AS sens,
           1.0 * SUM(human_label = 0 AND judge_label = 0) / NULLIF(SUM(human_label = 0), 0) AS spec
    FROM judge_calibration
), obs AS (
    SELECT 1.0 * SUM(judge_label) / COUNT(*) AS obs_rate FROM judge_scored
), checked AS (
    SELECT n_pos, n_neg, sens, spec, obs_rate,
           CASE WHEN n_pos < 50 OR n_neg < 50 THEN 'REFUSED: fewer than 50 calibration rows in a class'
                WHEN sens + spec - 1.0 <= 0.05 THEN 'REFUSED: sensitivity + specificity - 1 <= 0.05'
                ELSE 'ok' END AS status
    FROM cal, obs
)
SELECT n_pos, n_neg,
       ROUND(sens, 3) AS sensitivity,
       ROUND(spec, 3) AS specificity,
       ROUND(obs_rate, 3) AS observed,
       CASE WHEN status = 'ok'
            THEN ROUND(MAX(0.0, MIN(1.0, (obs_rate + spec - 1.0) / (sens + spec - 1.0))), 3) END AS corrected,
       status
FROM checked;
