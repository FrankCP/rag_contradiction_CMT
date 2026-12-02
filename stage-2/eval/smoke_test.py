import argparse
import json
import sys
import time
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent


def check(name, ok, detail=""):
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")
    return ok


def wait(url, timeout):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            if requests.get(f"{url}/health", timeout=5).ok:
                return True
        except requests.RequestException:
            pass
        time.sleep(5)
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:8000")
    ap.add_argument("--questions", default=str(HERE / "demo_questions.json"))
    ap.add_argument("--wait", type=int, default=600)
    ap.add_argument("--max-sec", type=float, default=180)
    ap.add_argument("--out", default=str(HERE / "smoke_results.json"))
    args = ap.parse_args()

    if not check("server is up", wait(args.url, args.wait), args.url):
        sys.exit(1)
    h = requests.get(f"{args.url}/health", timeout=10).json()
    ok = check("health", h.get("status") == "ok" and h.get("ollama") and h.get("chunks", 0) > 0, json.dumps(h))

    r = requests.post(f"{args.url}/search", json={"query": "Moscow Metro lines", "k": 3}, timeout=120)
    ok &= check("search returns results", r.ok and len(r.json().get("results", [])) == 3)
    r = requests.post(f"{args.url}/ask", json={"query": "x"}, timeout=30)
    ok &= check("bad input is rejected", r.status_code == 422, f"status {r.status_code}")

    questions = json.loads(Path(args.questions).read_text(encoding="utf-8"))
    rows = []
    for q in questions:
        t0 = time.time()
        r = requests.post(f"{args.url}/ask", json={"query": q["question"]}, timeout=args.max_sec + 60)
        sec = round(time.time() - t0, 1)
        if not r.ok:
            ok &= check(q["id"], False, f"status {r.status_code}")
            continue
        body = r.json()
        docs = {s["doc"] for s in body["sources"]} & set(q["docs"])
        real = [c for c in body["conflicts"] if c.get("hint", "conflict") == "conflict"]
        good = bool(body["answer"]) and bool(body["sources"]) and sec <= args.max_sec
        ok &= check(q["id"], good, f"{sec} s, gold docs {len(docs)}, conflicts {len(real)}, expected {q['expected']}")
        rows.append({"id": q["id"], "expected": q["expected"], "sec": sec, "gold_docs": len(docs),
                     "conflicts": len(real), "other": len(body["conflicts"]) - len(real), "answer": body["answer"]})

    n = len(rows)
    if n:
        hit = sum(r["gold_docs"] > 0 for r in rows)
        flag = lambda r: r["conflicts"] > 0
        tp = sum(flag(r) for r in rows if r["expected"] == "conflict")
        fa = sum(flag(r) for r in rows if r["expected"] != "conflict")
        print(f"\nretrieval hit {hit}/{n}; conflict flagged on {tp}/{sum(r['expected'] == 'conflict' for r in rows)} "
              f"conflict questions, false alarms on {fa}/{sum(r['expected'] != 'conflict' for r in rows)} others; "
              f"mean {sum(r['sec'] for r in rows) / n:.1f} s")
    Path(args.out).write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    print("ALL PASSED" if ok else "SOME CHECKS FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
