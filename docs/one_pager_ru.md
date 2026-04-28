# Unbake Test Assignment - One Pager (RU)

## Что решаем
Нужен API, который принимает `s3 presigned url` на вокал (после `htdemucs v4`) и возвращает текст песни с таймкодами (приоритет - по словам).

## Что предлагается
- Асинхронный API с job-моделью:
  - `POST /v1/transcriptions` - создать задачу
  - `GET /v1/transcriptions/{job_id}` - получить статус/результат
  - `GET /v1/transcriptions/{job_id}/lrc` - lrclib-совместимый формат
- Выход:
  - `segments` (строки/фразы с интервалами)
  - `words` (слово + start/end + confidence), если доступно

## Почему так
- На iOS удобно отправить задачу и опрашивать статус (без таймаутов длинных HTTP-запросов).
- Можно деградировать graceful: если word alignment упал, отдать segment-level.
- Идемпотентность по хешу источника снижает дубли и перерасход.

## Архитектура пайплайна
`ingest -> decode/normalize -> ASR -> forced alignment -> quality gates -> JSON/LRC`

Где quality gates:
- confidence-пороги
- re-decode для low-confidence участков
- language-consistency check

## Альтернативы
1. Cloud ASR: быстро стартовать, но дороже и vendor lock-in.
2. Self-hosted ASR: дешевле на масштабе, но сложнее в ops.
3. Hybrid (выбран): self-hosted как основной путь + cloud fallback.

## Метрики и проверка
Автооценка скриптом Python:
- `WER/CER` (качество текста)
- `median/p95` ошибки таймкодов
- `latency p50/p95`
- `cost/request`
- hallucination proxy

## Результаты прогона (на подготовленном benchmark)
- Baseline: лучше по latency/cost, хуже по точности.
- Candidate: лучше по quality/sync, немного дороже и медленнее.
- Рекомендация: Candidate как default, Baseline как fallback.

## Стоимость
- Baseline: ~`$0.02225` / request
- Candidate: ~`$0.02825` / request
- Оба ниже порога `>$0.05` (неприемлемо) для трека ~3 минуты.

## Риски и mitigation
- Каверы/измененный текст: не полагаться на внешние lyrics DB как GT.
- Артефакты демикса: re-decode и confidence gates.
- Плохой alignment: fallback на segment-level + `timing_mode`.
- Таймауты/длина: async queue + лимиты + retry policy.

## Что отправлять
- Этот one-pager + полный документ с обоснованием:
  - `docs/unbake_decision_doc.md`
  - `docs/api_contract.md`
