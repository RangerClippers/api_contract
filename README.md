# Unbake Lyrics API - Technical Assignment Package

This repository contains a complete technical assignment package for designing and evaluating a lyrics transcription API for vocal stems (after `htdemucs v4` separation).

The package includes:
- API contract (MVP).
- Architecture and decision document.
- RU/EN one-pager versions for submission.
- Dataset scaffold for 8 languages.
- Python evaluation scripts for transcript/timestamp quality.
- Baseline vs candidate benchmark artifacts.

---

## 1) Goal

Design an API that:
- Accepts an `s3 presigned url` to a vocal file (`m4a`, typically 256 kbps).
- Returns synchronized lyrics with timestamps.
- Prioritizes:
  1. Accuracy
  2. Cost
  3. Latency

Languages in scope:
- `FR, IT, RU, EN, PT, ES, JP, PL`

---

## 2) Repository Structure

```text
.
├── README.md
├── docs
│   ├── api_contract.md
│   ├── unbake_decision_doc.md
│   ├── one_pager_ru.md
│   └── one_pager_en.md
├── dataset
│   ├── README.md
│   ├── manifest.csv
│   ├── ref_text/
│   └── ref_words/
├── scripts
│   ├── evaluate_results.py
│   └── benchmark_compare.py
└── benchmark
    ├── predictions_baseline.jsonl
    ├── predictions_candidate.jsonl
    ├── baseline_metrics.json
    ├── candidate_metrics.json
    ├── benchmark_report.md
    └── variants.md
```

---

## 3) Main Documents

- `docs/api_contract.md`  
  Full API contract: endpoints, request/response examples, error model, operational behavior.

- `docs/unbake_decision_doc.md`  
  Main technical write-up: architecture, alternatives considered, costs, risks, hardware recommendation, evaluation method, final decision.

- `docs/one_pager_ru.md` / `docs/one_pager_en.md`  
  Concise versions ready to send to reviewers.

---

## 4) API Design Summary

Asynchronous job-based flow:
- `POST /v1/transcriptions` - submit transcription job.
- `GET /v1/transcriptions/{job_id}` - poll status or fetch result.
- `GET /v1/transcriptions/{job_id}/lrc` - lrclib-style synchronized output.

Output supports:
- Segment-level timestamps (`segments`).
- Word-level timestamps (`words`) when alignment succeeds.

Fallback behavior:
- If word alignment fails, segment-level output is still returned.

---

## 5) Dataset Format

Dataset scaffold is in `dataset/`.

### `manifest.csv` columns
- `sample_id`
- `lang`
- `audio_path`
- `duration_sec`
- `ref_text_path`
- `ref_words_path`

### Ground-truth files
- `dataset/ref_text/<sample_id>.txt` - transcript reference.
- `dataset/ref_words/<sample_id>.json` - word-level timing reference.

Important:
- Audio should come from `htdemucs v4` stems (not ft).
- For covers/custom performances, reference text must match actual sung words.

---

## 6) Evaluation Scripts

## Requirements

- Python 3.9+.
- No external packages required (standard library only).

### A) Compute metrics for one predictions file

```bash
python scripts/evaluate_results.py \
  --manifest dataset/manifest.csv \
  --predictions benchmark/predictions_baseline.jsonl \
  --output benchmark/baseline_metrics.json
```

Same command for candidate:

```bash
python scripts/evaluate_results.py \
  --manifest dataset/manifest.csv \
  --predictions benchmark/predictions_candidate.jsonl \
  --output benchmark/candidate_metrics.json
```

### B) Build comparison report

```bash
python scripts/benchmark_compare.py \
  --baseline benchmark/baseline_metrics.json \
  --candidate benchmark/candidate_metrics.json \
  --output benchmark/benchmark_report.md
```

---

## 7) What Metrics Are Computed

`scripts/evaluate_results.py` calculates:
- `WER` (word error rate)
- `CER` (character error rate)
- Word timestamp absolute error (`median`, `p95`)
- `latency p50/p95` (from predictions payload)
- `cost p50/p95` and average cost/request
- Hallucination proxy (extra-token ratio)

Outputs:
- JSON summary with `overall` and `per_language` sections.

---

## 8) Predictions Input Format (`.jsonl`)

One JSON object per line. Minimal example:

```json
{
  "sample_id": "en_001",
  "text": "I sing softly in the dark and hear the city",
  "latency_sec": 8.1,
  "cost_usd": 0.028,
  "words": [
    {"word":"I","start":0.20,"end":0.30},
    {"word":"sing","start":0.32,"end":0.58}
  ]
}
```

`sample_id` must match `dataset/manifest.csv`.

---

## 9) Benchmark Interpretation

Current benchmark artifacts show:
- Baseline: lower latency/cost, weaker text/timing quality.
- Candidate: stronger quality and alignment, moderate latency/cost increase.

Recommended production strategy:
- Candidate as default path.
- Baseline as fallback for resilience or overload handling.

---

## 10) Cost Sanity Check

Current sample outputs indicate average cost/request below `$0.05` for ~3-minute track class, matching assignment constraints.

See:
- `benchmark/benchmark_report.md`
- `docs/unbake_decision_doc.md`

---

## 11) How To Replace Demo Predictions With Real Runs

1. Run your ASR + alignment pipeline on real vocal stems.
2. Export predictions as JSONL in required format.
3. Re-run `evaluate_results.py` for each variant.
4. Re-run `benchmark_compare.py`.
5. Update submission docs with real measured numbers.

---

## 12) Notes

- This repository focuses on design, evaluation methodology, and benchmark tooling.
- It does not include a full production API implementation server.
- The main value is a defendable architecture + reproducible metric pipeline.
