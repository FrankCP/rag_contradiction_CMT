import argparse
import csv
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
QUOTA = {"value_change": 20, "entity_change": 12, "detail_added": 9, "detail_removed": 9}
FIELDS = ["id", "title", "change", "old", "new", "label", "update_suspected", "correction", "opinion",
          "date_in_text", "notes", "comment", "timestamp", "diff"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pairs", default=str(HERE.parent / "data" / "version-pairs" / "candidates.jsonl"))
    ap.add_argument("--out", default=str(HERE / "batch1.csv"))
    ap.add_argument("--per-article", type=int, default=3)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    rows = [json.loads(line) for line in open(args.pairs, encoding="utf-8")]
    random.seed(args.seed)
    random.shuffle(rows)
    used, taken, picked = Counter(), Counter(), []
    for kind, n in QUOTA.items():
        for r in rows:
            if taken[kind] == n:
                break
            if r["change"] == kind and used[r["title"]] < args.per_article:
                picked.append(r)
                used[r["title"]] += 1
                taken[kind] += 1
    random.shuffle(picked)

    with open(args.out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        for r in picked:
            w.writerow({**r, "label": "", "update_suspected": "", "correction": "", "opinion": "",
                        "date_in_text": "", "notes": ""})
    print(f"{len(picked)} pairs from {len(used)} articles -> {args.out}")
    print(dict(taken))


if __name__ == "__main__":
    main()
