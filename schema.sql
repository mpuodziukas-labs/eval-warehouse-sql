-- One row per eval run of one case. The natural key is (model, prompt_version, case_id, run_date).
CREATE TABLE eval_results (
    id             INTEGER PRIMARY KEY,
    model          TEXT    NOT NULL,
    prompt_version TEXT    NOT NULL,
    case_id        TEXT    NOT NULL,
    category       TEXT    NOT NULL,
    passed         INTEGER NOT NULL CHECK (passed IN (0, 1)),
    latency_ms     INTEGER NOT NULL CHECK (latency_ms >= 0),
    tokens         INTEGER NOT NULL CHECK (tokens >= 0),
    run_date       TEXT    NOT NULL,
    UNIQUE (model, prompt_version, case_id, run_date)
);
CREATE INDEX idx_model_version ON eval_results (model, prompt_version);
CREATE INDEX idx_category      ON eval_results (category);
CREATE INDEX idx_run_date      ON eval_results (run_date);

-- Planted analyst cases live in their own tables so the eval_results outputs stay reproducible.
-- Counts of runs and passes for two models by category (Simpson reversal case).
CREATE TABLE model_category_counts (
    scenario TEXT    NOT NULL,
    model    TEXT    NOT NULL,
    category TEXT    NOT NULL,
    runs     INTEGER NOT NULL CHECK (runs > 0),
    passes   INTEGER NOT NULL CHECK (passes >= 0 AND passes <= runs),
    UNIQUE (scenario, model, category)
);

-- One row per unit assigned to an experiment arm (sample ratio check).
CREATE TABLE ab_assignments (
    experiment TEXT    NOT NULL,
    unit_id    INTEGER NOT NULL,
    arm        TEXT    NOT NULL CHECK (arm IN ('A', 'B')),
    UNIQUE (experiment, unit_id)
);

-- One row per run, and a one-to-many annotation table (join fan-out case).
CREATE TABLE fanout_runs (
    run_id INTEGER PRIMARY KEY,
    passed INTEGER NOT NULL CHECK (passed = 0 OR passed = 1)
);
CREATE TABLE fanout_annotations (
    run_id    INTEGER NOT NULL REFERENCES fanout_runs (run_id),
    annotator TEXT    NOT NULL,
    label     TEXT    NOT NULL,
    UNIQUE (run_id, annotator)
);

-- Judge calibration: human label against automated judge label (1 = pass), and the scored set.
CREATE TABLE judge_calibration (
    item_id     INTEGER PRIMARY KEY,
    human_label INTEGER NOT NULL CHECK (human_label = 0 OR human_label = 1),
    judge_label INTEGER NOT NULL CHECK (judge_label = 0 OR judge_label = 1)
);
-- true_label exists only in this synthetic set, so a test can compare estimates with the truth.
CREATE TABLE judge_scored (
    item_id     INTEGER PRIMARY KEY,
    judge_label INTEGER NOT NULL CHECK (judge_label = 0 OR judge_label = 1),
    true_label  INTEGER NOT NULL CHECK (true_label = 0 OR true_label = 1)
);
