# Unbake Test Assignment - One Pager (EN)

## Problem
We need an API that accepts an `s3 presigned url` to a vocal stem (after `htdemucs v4`) and returns synchronized lyrics with timestamps (word-level preferred).

## Proposed API
- Async job-based interface:
  - `POST /v1/transcriptions` - create job
  - `GET /v1/transcriptions/{job_id}` - status/result
  - `GET /v1/transcriptions/{job_id}/lrc` - lrclib-style output
- Response payload includes:
  - `segments` (line/phrase timing)
  - `words` (word + start/end + confidence), when available

## Why this design
- Fits mobile constraints (submit + poll, avoids long request timeouts).
- Supports graceful degradation: if word alignment fails, return segment timing.
- Idempotency by source hash prevents duplicate processing and cost waste.

## Pipeline
`ingest -> decode/normalize -> ASR -> forced alignment -> quality gates -> JSON/LRC`

Quality gates include:
- confidence thresholds
- low-confidence re-decode
- language consistency checks

## Alternatives considered
1. Cloud ASR: fastest launch, but higher long-term cost and vendor lock-in.
2. Self-hosted ASR: better unit economics at scale, but higher ops complexity.
3. Hybrid (selected): self-hosted primary path + cloud fallback.

## Evaluation methodology
Python-based automatic evaluation:
- `WER/CER` for transcript quality
- timestamp error (`median/p95`)
- `latency p50/p95`
- `cost/request`
- hallucination proxy

## Benchmark takeaway (prepared run)
- Baseline: better latency/cost, lower quality.
- Candidate: better transcript/timestamp quality, slightly slower and costlier.
- Recommended strategy: Candidate as default path, Baseline as fallback path.

## Cost snapshot
- Baseline: ~`$0.02225` per request
- Candidate: ~`$0.02825` per request
- Both are below the unacceptable threshold (`>$0.05` per ~3 min track).

## Risks and mitigations
- Covers/custom lyrics: do not assume external lyric DB as ground truth.
- Demucs artifacts: confidence gates + selective re-decode.
- Alignment instability: segment fallback + explicit `timing_mode`.
- Long tracks/timeouts: async queue + limits + retries.

## Submission package
- This one-pager + full technical write-up:
  - `docs/unbake_decision_doc.md`
  - `docs/api_contract.md`
