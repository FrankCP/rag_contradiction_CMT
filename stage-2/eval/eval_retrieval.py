import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from app import config, kb
from app.ppr import GraphSearch
from app.retrieval import HybridIndex


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questions", default=str(HERE / "demo_questions.json"))
    ap.add_argument("--k", type=int, default=config.TOP_K)
    ap.add_argument("--out", default=str(HERE / "retrieval_results.json"))
    args = ap.parse_args()

    questions = json.loads(Path(args.questions).read_text(encoding="utf-8"))
    chunks = kb.chunks(kb.load())
    index = HybridIndex(chunks, GraphSearch(chunks))
    rows = []
    for q in questions:
        gold = set(q["docs"])
        row = {"id": q["id"], "expected": q["expected"]}
        for mode in ("hybrid", "ppr"):
            t0 = time.time()
            res = index.search(q["question"], args.k, mode)
            found = {r["doc"] for r in res} & gold
            row[mode] = {"hit": bool(found), "sides": len(found), "both": len(found) >= 2,
                         "graph_added": sum(r["via"] == "graph" for r in res), "sec": round(time.time() - t0, 2)}
        rows.append(row)
        print(f"{q['id']} hybrid sides={row['hybrid']['sides']} ppr sides={row['ppr']['sides']} "
              f"(+{row['ppr']['graph_added']} from graph)")

    print(f"\n{len(rows)} questions, k={args.k}")
    for mode in ("hybrid", "ppr"):
        hit = sum(r[mode]["hit"] for r in rows)
        both = sum(r[mode]["both"] for r in rows)
        sec = sum(r[mode]["sec"] for r in rows) / len(rows)
        print(f"{mode:<7} hit@k {hit}/{len(rows)}  both sides {both}/{len(rows)}  mean {sec:.2f} s")
    Path(args.out).write_text(json.dumps(rows, indent=1), encoding="utf-8")
    print(f"saved {args.out}")


if __name__ == "__main__":
    main()
