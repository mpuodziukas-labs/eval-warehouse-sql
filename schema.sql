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
