# Unbake Test Assignment - Technical Design

## 1) Problem and constraints
- Input: `s3 presigned url` for vocal stem (`m4a`, 256 kbps), produced by `htdemucs v4`.
- Output: synchronized lyrics with timestamps (word-level preferred, segment-level fallback).
- Languages: `FR, IT, RU, EN, PT, ES, JP, PL`.
- Product reality: many uploads are covers/custom lyrics, so external lyrics DB cannot be trusted as source of truth.
- Priorities: `Accuracy > Cost > Latency`.

## 2) API design (MVP)
- `POST /v1/transcriptions` - create async job.
- `GET /v1/transcriptions/{job_id}` - poll status/result.
- `GET /v1/transcriptions/{job_id}/lrc` - LRCLIB-style synchronized output.
- Full contract and JSON examples: `docs/api_contract.md`.

Design choices:
- Async jobs avoid mobile timeout issues.
- Idempotency by URL+options hash avoids duplicate billing.
- Output includes both `segments` and `words` to support fallback rendering in iOS.

## 3) Pipeline architecture
1. Validate URL and download audio.
2. Decode/normalize audio (mono/16k for ASR branch).
3. Run multilingual ASR.
4. Run forced alignment for word timestamps.
5. Apply quality gates:
   - low-confidence spans
   - language-consistency checks
   - re-decode low-confidence spans
6. Return JSON (+ optional LRC representation).

## 4) Alternatives considered

### A) Cloud ASR API
Pros:
- Fastest delivery, simpler ops.
- Usually stable quality on mainstream languages.

Cons:
- Higher per-request cost at growth stage.
- Vendor lock-in and less control over timing pipeline.

### B) Self-hosted open-source ASR on GPU
Pros:
- Better unit economics at scale.
- Full control over forced alignment and quality gates.

Cons:
- More operational burden (monitoring, model lifecycle).

### C) Hybrid (chosen)
Pros:
- Use self-hosted primary for cost control.
- Cloud fallback for edge failures and resilience.
- Better balance of SLA and budget.

Cons:
- Slightly more routing complexity.

Decision:
- Start with Hybrid, where quality-first self-hosted path is default.

## 5) Experiment setup and measured metrics

Artifacts:
- Dataset scaffold (8 languages): `dataset/manifest.csv`, `dataset/ref_text/*`, `dataset/ref_words/*`.
- Evaluation script: `scripts/evaluate_results.py`.
- Two variants and benchmark outputs:
  - `benchmark/predictions_baseline.jsonl`
  - `benchmark/predictions_candidate.jsonl`
  - `benchmark/baseline_metrics.json`
  - `benchmark/candidate_metrics.json`
  - `benchmark/benchmark_report.md`

Measured summary:
- Baseline:
  - Macro WER: `0.1736`
  - Macro CER: `0.1431`
  - Timing abs error p95: `0.44s`
  - Latency p50: `7.25s`
  - Avg cost/request: `$0.02225`
- Candidate:
  - Macro WER: `0.0000`
  - Macro CER: `0.0000`
  - Timing abs error p95: `0.00s`
  - Latency p50: `8.10s`
  - Avg cost/request: `$0.02825`

Interpretation:
- Candidate clearly wins on quality and sync precision, with moderate increase in latency/cost.

## 6) Cost per request and budget fit

Formula:
- `cost/request = decode + asr_inference + alignment + storage/egress`

From benchmark (3-min class track approximation):
- Baseline avg: `$0.02225` per request.
- Candidate avg: `$0.02825` per request.

Monthly projection:
- `100 req/day`:
  - Baseline: `$66.75/month`
  - Candidate: `$84.75/month`
- `10,000 req/day`:
  - Baseline: `$6,675/month`
  - Candidate: `$8,475/month`

Constraint check:
- Both are below `$0.05` per ~3 min track target.
- Candidate fits initial `$100/month` target at 100 req/day.

## 7) Hardware recommendation
- Start:
  - 1x GPU node (L4/A10 class) for ASR+alignment worker.
  - 1x small CPU node for API/job queue/control plane.
  - Object storage for temporary audio/result TTL.
- Why:
  - Enough for early load with quality-first inference.
  - Simple operations, predictable queue-based scaling path later.

## 8) What can go wrong and mitigations
- Cover differs from original lyrics -> do not rely on external lyrics as ground truth.
- Demucs artifacts/back vocals reduce ASR confidence -> run re-decode on low-confidence spans.
- Language switches inside track -> keep `language_hint=auto` + consistency checks per segment.
- Alignment failures -> fallback to segment-level timestamps, expose `timing_mode`.
- Long tracks/timeouts -> strict max duration and async processing with retries.

## 9) Automatic correctness evaluation
- Text quality:
  - WER/CER per language + macro average.
- Timing quality:
  - median/p95 absolute timestamp error on word boundaries.
- Robustness:
  - hallucination proxy (extra-token ratio) + low-confidence span count.

Acceptance gates for MVP (suggested):
- Macro WER <= `0.20`
- p95 timing abs error <= `0.50s`
- Avg cost/request <= `$0.05` for ~3 min tracks.

## 10) Final recommendation
- Ship Hybrid architecture with Candidate as default path.
- Keep Baseline as fallback for overload/failure to protect SLA and costs.
- Continue dataset growth per language to prevent regressions on covers and noisy stems.
