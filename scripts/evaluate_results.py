import argparse
import csv
import json
import math
import re
import statistics
from pathlib import Path


SPACE_LANGS = {"fr", "it", "ru", "en", "pt", "es", "pl"}


def normalize_text(text: str, _lang: str) -> str:
    text = text.strip().lower()
    text = text.replace("ё", "е")
    text = re.sub(r"[^\w\s\u3040-\u30ff\u4e00-\u9fff]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def tokenize(text: str, lang: str):
    norm = normalize_text(text, lang)
    if not norm:
        return []
    if lang in SPACE_LANGS:
        return norm.split()
    return list(norm.replace(" ", ""))


def levenshtein(a, b):
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        curr = [i]
        for j, cb in enumerate(b, start=1):
            ins = curr[j - 1] + 1
            delete = prev[j] + 1
            sub = prev[j - 1] + (0 if ca == cb else 1)
            curr.append(min(ins, delete, sub))
        prev = curr
    return prev[-1]


def error_rate(ref_tokens, hyp_tokens):
    if not ref_tokens:
        return 0.0 if not hyp_tokens else 1.0
    return levenshtein(ref_tokens, hyp_tokens) / len(ref_tokens)


def percentile(sorted_vals, p):
    if not sorted_vals:
        return math.nan
    idx = (len(sorted_vals) - 1) * p
    lo = math.floor(idx)
    hi = math.ceil(idx)
    if lo == hi:
        return sorted_vals[int(idx)]
    w = idx - lo
    return sorted_vals[lo] * (1 - w) + sorted_vals[hi] * w


def load_manifest(path: Path):
    rows = {}
    with path.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows[row["sample_id"]] = row
    return rows


def load_predictions(path: Path):
    preds = {}
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            item = json.loads(line)
            preds[item["sample_id"]] = item
    return preds


def load_ref_text(path: Path):
    return path.read_text(encoding="utf-8").strip()


def load_ref_words(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def compute_metrics(manifest, preds, root: Path):
    by_lang = {}
    word_timing_errors = []
    latency = []
    costs = []
    hallucination = []

    for sample_id, row in manifest.items():
        if sample_id not in preds:
            continue
        pred = preds[sample_id]
        lang = row["lang"]

        ref_text = load_ref_text(root / row["ref_text_path"])
        ref_tokens = tokenize(ref_text, lang)
        hyp_tokens = tokenize(pred.get("text", ""), lang)
        wer = error_rate(ref_tokens, hyp_tokens)

        ref_chars = list(normalize_text(ref_text, lang).replace(" ", ""))
        hyp_chars = list(normalize_text(pred.get("text", ""), lang).replace(" ", ""))
        cer = error_rate(ref_chars, hyp_chars)

        extra = max(0, len(hyp_tokens) - len(ref_tokens))
        hall_proxy = extra / max(1, len(ref_tokens))

        stats = by_lang.setdefault(lang, {"wer": [], "cer": [], "hall": []})
        stats["wer"].append(wer)
        stats["cer"].append(cer)
        stats["hall"].append(hall_proxy)
        hallucination.append(hall_proxy)

        if "latency_sec" in pred:
            latency.append(float(pred["latency_sec"]))
        if "cost_usd" in pred:
            costs.append(float(pred["cost_usd"]))

        ref_words = load_ref_words(root / row["ref_words_path"])
        hyp_words = pred.get("words", [])
        n = min(len(ref_words), len(hyp_words))
        for i in range(n):
            r = ref_words[i]
            h = hyp_words[i]
            rs = float(r["start"])
            hs = float(h.get("start", 0))
            re_ = float(r["end"])
            he = float(h.get("end", 0))
            word_timing_errors.append(abs(rs - hs))
            word_timing_errors.append(abs(re_ - he))

    per_lang = {}
    for lang, vals in by_lang.items():
        per_lang[lang] = {
            "wer": statistics.mean(vals["wer"]) if vals["wer"] else math.nan,
            "cer": statistics.mean(vals["cer"]) if vals["cer"] else math.nan,
            "hallucination_proxy": statistics.mean(vals["hall"]) if vals["hall"] else math.nan,
        }

    wte_sorted = sorted(word_timing_errors)
    lat_sorted = sorted(latency)
    cost_sorted = sorted(costs)

    overall = {
        "samples_evaluated": sum(len(v["wer"]) for v in by_lang.values()),
        "macro_wer": statistics.mean([v["wer"] for v in per_lang.values()]) if per_lang else math.nan,
        "macro_cer": statistics.mean([v["cer"] for v in per_lang.values()]) if per_lang else math.nan,
        "hallucination_proxy": statistics.mean(hallucination) if hallucination else math.nan,
        "timing_abs_error_median_sec": percentile(wte_sorted, 0.5),
        "timing_abs_error_p95_sec": percentile(wte_sorted, 0.95),
        "latency_p50_sec": percentile(lat_sorted, 0.5),
        "latency_p95_sec": percentile(lat_sorted, 0.95),
        "cost_p50_usd": percentile(cost_sorted, 0.5),
        "cost_p95_usd": percentile(cost_sorted, 0.95),
        "avg_cost_usd": statistics.mean(costs) if costs else math.nan,
    }
    return {"overall": overall, "per_language": per_lang}


def main():
    parser = argparse.ArgumentParser(description="Evaluate transcript quality and timing.")
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--predictions", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    root = Path(".").resolve()
    manifest = load_manifest(Path(args.manifest))
    preds = load_predictions(Path(args.predictions))
    result = compute_metrics(manifest, preds, root)

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
