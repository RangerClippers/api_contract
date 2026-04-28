# Unbake Lyrics API Contract (MVP)

## Goals
- Input: `s3 presigned url` to separated vocal track (`m4a`, 256 kbps, htdemucs v4 output).
- Output: transcription with synchronized timestamps.
- Priority: `accuracy > cost > latency`.
- Timestamp granularity: word-level preferred, segment-level fallback.

## Endpoints

### POST `/v1/transcriptions`
Creates asynchronous transcription job.

Request:
```json
{
  "source_url": "https://s3.example.com/presigned-url",
  "source_format": "m4a",
  "language_hint": "auto",
  "timestamp_granularity": "word",
  "client_request_id": "ios-uuid-1234",
  "track_meta": {
    "title": "optional",
    "artist": "optional",
    "duration_sec": 183
  }
}
```

Validation:
- `source_url` required, HTTPS only, max download size limit.
- `source_format` currently supports `m4a`, `wav`, `flac`.
- `language_hint`: `auto|fr|it|ru|en|pt|es|ja|pl`.

Response `202 Accepted`:
```json
{
  "job_id": "tr_01J...",
  "status": "queued",
  "idempotency_key": "sha256:9f...",
  "created_at": "2026-04-28T09:00:00Z",
  "poll_url": "/v1/transcriptions/tr_01J..."
}
```

### GET `/v1/transcriptions/{job_id}`
Returns current status or final result.

`200 OK` (processing):
```json
{
  "job_id": "tr_01J...",
  "status": "processing",
  "progress": 0.58,
  "updated_at": "2026-04-28T09:00:20Z"
}
```

`200 OK` (done):
```json
{
  "job_id": "tr_01J...",
  "status": "done",
  "language": "en",
  "duration_sec": 182.94,
  "text": "Complete merged transcript",
  "segments": [
    {
      "id": 0,
      "start_ms": 820,
      "end_ms": 2920,
      "text": "I hear the city breathing",
      "confidence": 0.93
    }
  ],
  "words": [
    {
      "segment_id": 0,
      "word": "I",
      "start_ms": 820,
      "end_ms": 910,
      "confidence": 0.96
    },
    {
      "segment_id": 0,
      "word": "hear",
      "start_ms": 920,
      "end_ms": 1180,
      "confidence": 0.94
    }
  ],
  "quality": {
    "avg_confidence": 0.89,
    "low_confidence_spans": 1,
    "hallucination_risk": "low"
  },
  "timing_mode": "word",
  "pipeline_version": "2026-04-28.1",
  "created_at": "2026-04-28T09:00:00Z",
  "completed_at": "2026-04-28T09:00:47Z"
}
```

### GET `/v1/transcriptions/{job_id}/lrc`
Returns LRCLIB-style synchronized lyrics payload.

`200 OK`:
```json
{
  "id": "tr_01J...",
  "language": "en",
  "syncedLyrics": "[00:00.82] I hear the city breathing\n[00:02.21] under neon skies",
  "plainLyrics": "I hear the city breathing\nunder neon skies"
}
```

## Errors
- `400 invalid_request` - unsupported format, invalid params.
- `401 unauthorized` - missing/invalid auth token.
- `413 payload_too_large` - source file too big.
- `422 media_unreadable` - corrupted URL/audio decode failed.
- `429 rate_limited` - too many requests.
- `500 internal_error` - unexpected failure.

Error format:
```json
{
  "error": {
    "code": "media_unreadable",
    "message": "Could not decode source audio",
    "retryable": false
  }
}
```

## Operational Rules
- Async jobs with queue.
- Idempotency key by canonicalized `source_url` hash + request options.
- Result retention TTL: 7 days.
- Max processing timeout: 5 minutes for <= 6 min audio.
- Fallback to segment-only timing if forced alignment fails.
- Low-confidence regions marked in `quality`.

## Why this contract
- Matches mobile usage pattern (submit + poll).
- Compatible with lrclib-like consumption (`syncedLyrics`).
- Keeps word-level precision when available, without failing hard when unavailable.
