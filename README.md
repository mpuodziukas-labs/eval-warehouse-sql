# eval-warehouse-sql

AI teams cannot tell which prompt or model version regressed, which test cases are flaky, or where latency hurts; this answers those questions with plain SQL over a warehouse of LLM eval results.

## Run it in 60 seconds

```
python3 -m pip install pytest
python3 evaluate.py
python3 -m pytest -q
```

## Results

| bad caught | good passed |
|---|---|
| 1/1 | 1/1 |

## Honesty Statement

Synthetic data. Not production, not client data.

## Limitations

Small synthetic corpus. Replace before drawing conclusions.
