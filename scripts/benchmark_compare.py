import argparse
import json
from pathlib import Path


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def monthly_cost(avg_cost, requests_per_day):
    return avg_cost * requests_per_day * 30


def main():
    parser = argparse.ArgumentParser(description="Compare baseline and candidate metrics.")
    parser.add_argument("--baseline", required=True)
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    baseline = load_json(Path(args.baseline))
    candidate = load_json(Path(args.candidate))
    b = baseline["overall"]
    c = candidate["overall"]

    lines = [
        "# Benchmark Results",
        "",
        "## Overall",
        "",
        "| Metric | Baseline | Candidate |",
        "|---|---:|---:|",
        f"| Macro WER | {b['macro_wer']:.4f} | {c['macro_wer']:.4f} |",
        f"| Macro CER | {b['macro_cer']:.4f} | {c['macro_cer']:.4f} |",
        f"| Hallucination proxy | {b['hallucination_proxy']:.4f} | {c['hallucination_proxy']:.4f} |",
        f"| Timing median abs error (sec) | {b['timing_abs_error_median_sec']:.4f} | {c['timing_abs_error_median_sec']:.4f} |",
        f"| Timing p95 abs error (sec) | {b['timing_abs_error_p95_sec']:.4f} | {c['timing_abs_error_p95_sec']:.4f} |",
        f"| Latency p50 (sec) | {b['latency_p50_sec']:.2f} | {c['latency_p50_sec']:.2f} |",
        f"| Latency p95 (sec) | {b['latency_p95_sec']:.2f} | {c['latency_p95_sec']:.2f} |",
        f"| Avg cost/request (USD) | {b['avg_cost_usd']:.4f} | {c['avg_cost_usd']:.4f} |",
        "",
        "## Cost Projection",
        "",
        "| Scenario | Baseline monthly USD | Candidate monthly USD |",
        "|---|---:|---:|",
        f"| 100 requests/day | {monthly_cost(b['avg_cost_usd'], 100):.2f} | {monthly_cost(c['avg_cost_usd'], 100):.2f} |",
        f"| 10,000 requests/day | {monthly_cost(b['avg_cost_usd'], 10000):.2f} | {monthly_cost(c['avg_cost_usd'], 10000):.2f} |",
        "",
        "## Recommendation",
        "",
        "- Candidate is preferred when transcript quality is top priority.",
        "- Baseline is cheaper and faster; use as fallback path for low-value or short clips.",
        "- Suggested production mode: hybrid routing with confidence-based escalation.",
    ]

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(lines), encoding="utf-8")
    print(f"Written {output}")


if __name__ == "__main__":
    main()
