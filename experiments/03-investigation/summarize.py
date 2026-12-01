"""Summarize the archived trial records. Run in the experiment directory."""
import argparse
import json
from pathlib import Path
from statistics import mean, median


def summarize(rows):
    print("| Design | Pass | Unsupported | Data calls | Model calls | Input / output tokens | Median seconds | Mean seconds | Est. $ / 1,000 |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for mode in ("fixed", "single", "critique"):
        group = [r for r in rows if r["mode"] == mode]
        times = [r["elapsed_s"] for r in group]
        calls = [c for r in group for c in r["model_calls"]]
        tokens = [sum(c[k] for c in calls) for k in ("prompt_tokens", "completion_tokens")]
        # Illustrative compute cost at $1 per active runner-hour, sequential requests.
        cost = mean(times) * 1000 / 3600
        print(f"| {mode} | {sum(r['passed'] for r in group)}/{len(group)} | "
              f"{sum(r['unsupported'] for r in group)} | {sum(len(r['evidence']) for r in group)} | "
              f"{len(calls)} | {tokens[0]} / {tokens[1]} | {median(times):.2f} | {mean(times):.2f} | {cost:.2f} |")
    print()
    print("| Case | Fixed passes | Single passes | Critique passes |")
    print("| --- | ---: | ---: | ---: |")
    for case in dict.fromkeys(r["case"] for r in rows):
        scores = []
        for mode in ("fixed", "single", "critique"):
            group = [r for r in rows if r["case"] == case and r["mode"] == mode]
            scores.append(f"{sum(r['passed'] for r in group)}/{len(group)}")
        print("| " + " | ".join([case] + scores) + " |")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="?", default="runs.jsonl", type=Path)
    summarize([json.loads(line) for line in parser.parse_args().runs.read_text().splitlines()])
