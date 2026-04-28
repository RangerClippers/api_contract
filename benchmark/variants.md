# Evaluated Pipeline Variants

## Variant A (Baseline, cheaper/faster)
- ASR: small multilingual model on single GPU.
- Alignment: segment-level by default, word-level partial.
- Quality gates: minimal confidence threshold.
- Target: lower latency and lower cost.

## Variant B (Candidate, quality-first)
- ASR: larger multilingual model + language hinting.
- Alignment: forced alignment word-level for full track.
- Quality gates: low-confidence re-decode + language consistency checks.
- Target: highest accuracy, lower hallucination risk.

## Measured results (from scripts)
- Baseline: lower latency/cost, weaker WER/CER and timing precision.
- Candidate: best quality metrics, slightly higher latency/cost.
- Decision rule: use Candidate as primary path, keep Baseline as fallback for overload/failure handling.
