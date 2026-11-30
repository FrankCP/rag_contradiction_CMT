import argparse
import csv
from collections import Counter

ALIAS = {"update": "temporal_update"}
FLAGS = ["update_suspected", "correction", "opinion"]


def norm(v):
    v = v.strip().lower().replace(" ", "_")
    return ALIAS.get(v, v)


def load(path):
    with open(path, encoding="utf-8-sig") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(a) | set(b)) / n ** 2
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def yes(v):
    return v.strip().lower() in ("y", "yes")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--a", required=True)
    p.add_argument("--b", required=True)
    p.add_argument("--out", default="disagreements.csv")
    args = p.parse_args()

    a, b = load(args.a), load(args.b)
    ids = [i for i in a if i in b]
    la = [norm(a[i]["label"]) for i in ids]
    lb = [norm(b[i]["label"]) for i in ids]
    labels = sorted(set(la) | set(lb))

    agree = sum(x == y for x, y in zip(la, lb))
    print(f"pairs: {len(ids)}  agreement: {agree}/{len(ids)} ({agree / len(ids):.0%})  kappa: {kappa(la, lb):.3f}")

    cm = Counter(zip(la, lb))
    width = max(map(len, labels)) + 2
    print("\nrows = A, columns = B")
    print(" " * width + "".join(l[:6].rjust(8) for l in labels))
    for x in labels:
        print(x.ljust(width) + "".join(str(cm[(x, y)]).rjust(8) for y in labels))

    print("\nper class (one vs rest):")
    for c in labels:
        print(f"  {c:<18} kappa {kappa([x == c for x in la], [y == c for y in lb]):.2f}")

    both = [i for i, x, y in zip(ids, la, lb) if x == y == "contradiction"]
    if both:
        print(f"\nflags on {len(both)} pairs both labelled contradiction:")
        for f in FLAGS:
            same = sum(yes(a[i].get(f, "")) == yes(b[i].get(f, "")) for i in both)
            print(f"  {f:<17} {same}/{len(both)}")

    with open(args.out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["id", "title", "old", "new", "comment", "label_a", "label_b", "notes_a", "notes_b", "final", "reason"])
        for i, x, y in zip(ids, la, lb):
            if x != y:
                w.writerow([i, a[i]["title"], a[i]["old"], a[i]["new"], a[i]["comment"], x, y,
                            a[i].get("notes", ""), b[i].get("notes", ""), "", ""])
    print(f"\n{len(ids) - agree} disagreements written to {args.out}")


if __name__ == "__main__":
    main()
