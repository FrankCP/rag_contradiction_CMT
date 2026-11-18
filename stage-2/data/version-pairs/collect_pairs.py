import argparse
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from app.normalize import names, norm_text, numbers, words
from test_wiki_api import REVERT_TAGS, api, changed_lines, revision, sentence_pairs, text, PROPS

MARKUP = ("|", "thumb", "Category:", "=", "*", "#", "!", "{", "File:", "Image:")
REVERT_COMMENT = re.compile(r"\b(rv|rvv|revert|reverted|undid|undo|vandal|rollback)\b", re.I)


def months(start, end):
    y, m = start.year, start.month
    while (y, m) <= (end.year, end.month):
        first = date(y, m, 1)
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
        last = date.fromordinal(date(y, m, 1).toordinal() - 1)
        yield max(first, start), min(last, end)


def window(title, a, b, limit):
    data = api({"action": "query", "prop": "revisions", "titles": title, "rvdir": "newer", "rvslots": "main",
                "rvstart": f"{a}T00:00:00Z", "rvend": f"{b}T23:59:59Z", "rvlimit": limit, "rvprop": PROPS})
    page = data["query"]["pages"][0]
    return [] if page.get("missing") else page.get("revisions", [])


def usable(s):
    return len(s) > 30 and not s.startswith(MARKUP) and "||" not in s and "=" not in s[:15]


def change_type(old, new):
    if norm_text(old) == norm_text(new):
        return "copy_edit"
    a, b = Counter(numbers(old)), Counter(numbers(new))
    gone, added = list((a - b).elements()), list((b - a).elements())
    for x in list(gone):
        y = next((y for y in added if x.startswith(y) or y.startswith(x)), None)
        if y:
            gone.remove(x)
            added.remove(y)
    if gone and added:
        return "value_change"
    if gone or added:
        return "detail_added" if added else "detail_removed"
    if names(old) ^ names(new) and words(old) != words(new):
        return "entity_change"
    return "copy_edit"


def skip_revision(r):
    return (set(r.get("tags", [])) & REVERT_TAGS or REVERT_COMMENT.search(r.get("comment", ""))
            or r.get("user", "").lower().endswith("bot"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--titles-file", default=str(HERE / "titles.txt"))
    ap.add_argument("--start", default="2026-07-01")
    ap.add_argument("--end", default="2026-11-15")
    ap.add_argument("--per-month", type=int, default=20)
    ap.add_argument("--out", default=str(HERE / "candidates.jsonl"))
    args = ap.parse_args()

    titles = [t.strip() for t in Path(args.titles_file).read_text(encoding="utf-8").splitlines()
              if t.strip() and not t.startswith("#")]
    out = Path(args.out)
    done = set()
    if out.exists():
        done = {(r["title"], r["revid"]) for r in map(json.loads, out.open(encoding="utf-8"))}
    seen, stats = set(), Counter()
    with out.open("a", encoding="utf-8") as f:
        for title in titles:
            n_title = 0
            for a, b in months(date.fromisoformat(args.start), date.fromisoformat(args.end)):
                revs = window(title, a, b, args.per_month)
                by_id = {r["revid"]: r for r in revs}
                for r in revs:
                    if not r.get("parentid") or skip_revision(r) or (title, r["revid"]) in done:
                        continue
                    parent = by_id.get(r["parentid"]) or revision(r["parentid"])
                    by_id[r["parentid"]] = parent
                    for old_line, new_line in changed_lines(text(parent), text(r)):
                        for old, new in sentence_pairs(old_line, new_line):
                            kind = change_type(old, new)
                            stats[kind] += 1
                            if kind == "copy_edit" or not (usable(old) and usable(new)) or (old, new) in seen:
                                continue
                            seen.add((old, new))
                            n_title += 1
                            f.write(json.dumps({
                                "id": f"{r['revid']}-{n_title}", "title": title, "revid": r["revid"],
                                "parentid": r["parentid"], "timestamp": r["timestamp"], "anon": r.get("anon", False),
                                "comment": r.get("comment", ""), "change": kind, "old": old, "new": new,
                                "diff": f"https://en.wikipedia.org/w/index.php?diff={r['revid']}&oldid={r['parentid']}",
                                "license": "CC BY-SA 4.0"}, ensure_ascii=False) + "\n")
                            f.flush()
            print(f"{title}: {n_title} candidates")

    total = Counter(json.loads(line)["change"] for line in out.open(encoding="utf-8"))
    print(f"\nall sentence pairs this run: {dict(stats)}")
    print(f"candidates in {out.name}: {sum(total.values())} {dict(total)}")


if __name__ == "__main__":
    main()
