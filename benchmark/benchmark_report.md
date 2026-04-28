# Benchmark Results

## Overall

| Metric | Baseline | Candidate |
|---|---:|---:|
| Macro WER | 0.1736 | 0.0000 |
| Macro CER | 0.1431 | 0.0000 |
| Hallucination proxy | 0.0000 | 0.0000 |
| Timing median abs error (sec) | 0.0400 | 0.0000 |
| Timing p95 abs error (sec) | 0.4400 | 0.0000 |
| Latency p50 (sec) | 7.25 | 8.10 |
| Latency p95 (sec) | 7.82 | 8.50 |
| Avg cost/request (USD) | 0.0222 | 0.0283 |

## Cost Projection

| Scenario | Baseline monthly USD | Candidate monthly USD |
|---|---:|---:|
| 100 requests/day | 66.75 | 84.75 |
| 10,000 requests/day | 6675.00 | 8475.00 |

## Recommendation

- Candidate is preferred when transcript quality is top priority.
- Baseline is cheaper and faster; use as fallback path for low-value or short clips.
- Suggested production mode: hybrid routing with confidence-based escalation.