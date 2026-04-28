# Dataset Preparation Guide

## Target languages
- `fr`, `it`, `ru`, `en`, `pt`, `es`, `ja`, `pl`

## Folder layout
- `dataset/manifest.csv` - master list of evaluation items.
- `dataset/ref_text/<sample_id>.txt` - reference text transcript.
- `dataset/ref_words/<sample_id>.json` - word-level timestamp ground truth.
- `dataset/audio/` - place local vocal files (from htdemucs v4).

## Manifest format
Columns:
- `sample_id`
- `lang`
- `audio_path`
- `duration_sec`
- `ref_text_path`
- `ref_words_path`

## Ground truth requirements
- Audio must be separated with `htdemucs v4` (not `ft`).
- Reference text should match the vocal actually sung (for covers, do not use original lyrics blindly).
- Word timestamps should be aligned to vocal start/end in seconds.

## Scaling recommendation
- Minimum for first pass: 3-5 tracks per language.
- Better confidence: 10+ tracks per language with different vocal styles (solo, harmonies, noisy separation artifacts).
