import argparse
import difflib
import html
import json
import os
import re
import time

import requests

API = "https://en.wikipedia.org/w/api.php"
CONTACT = os.environ.get("WIKI_CONTACT", "HSE University lab script")
HEADERS = {"User-Agent": f"stage2-contradiction-research/0.1 ({CONTACT})"}
HERE = os.path.dirname(os.path.abspath(__file__))
REVERT_TAGS = {"mw-reverted", "mw-undo", "mw-rollback", "mw-manual-revert"}
PROPS = "ids|timestamp|user|comment|tags|content"


def api(params, tries=6):
    for i in range(tries):
        r = requests.get(API, params={**params, "format": "json", "formatversion": 2, "maxlag": 5},
                         headers=HEADERS, timeout=120)
        if r.status_code in (429, 503):
            wait = int(r.headers.get("Retry-After", 2 ** (i + 1)))
            print(f"  rate limited, waiting {wait} s")
            time.sleep(wait)
            continue
        r.raise_for_status()
        time.sleep(1.0)
        return r.json()
    r.raise_for_status()


def text(rev):
    return rev.get("slots", {}).get("main", {}).get("content", "")


def revisions(title, start, end, limit):
    data = api({"action": "query", "prop": "revisions", "titles": title, "rvdir": "newer", "rvslots": "main",
                "rvstart": f"{start}T00:00:00Z", "rvend": f"{end}T23:59:59Z", "rvlimit": limit, "rvprop": PROPS})
    return data["query"]["pages"][0].get("revisions", [])


def revision(revid):
    data = api({"action": "query", "prop": "revisions", "revids": revid, "rvslots": "main", "rvprop": PROPS})
    return data["query"]["pages"][0]["revisions"][0]


MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]
MONEY = {"us$": "US$", "usd": "US$", "gbp": "£", "£": "£", "euro": "€", "eur": "€", "€": "€", "inr": "₹", "jpy": "¥",
         "rub": "₽", "cad": "CA$", "aud": "A$"}
KEEP_TEXT = {"lang", "small", "nowrap", "nobr", "abbr", "em", "smaller", "big", "noitalic", "transl", "ill"}
DATES = {"start date", "end date", "birth date", "death date", "start date and age", "birth date and age",
         "death date and age", "dts"}


def date_text(parts):
    nums = [p for p in parts if p.strip().isdigit()][:3]
    if not nums:
        return ""
    y = nums[0]
    m = MONTHS[int(nums[1]) - 1] + " " if len(nums) > 1 and 1 <= int(nums[1]) <= 12 else ""
    d = f"{int(nums[2])}, " if len(nums) > 2 and m else ""
    return f"{m}{d}{y}"


def template(m):
    parts = [p.strip() for p in m.group(1).split("|")]
    name, args = parts[0].lower().strip(), [p for p in parts[1:] if "=" not in p]
    named = dict(p.split("=", 1) for p in parts[1:] if "=" in p)
    if name in ("as of", "asof"):
        lead = "as of" if named.get("lc", "").strip() else "As of"
        return f"{lead} {date_text(args)}".strip()
    if name in MONEY and args:
        return f"{MONEY[name]}{args[0]}"
    if name in ("convert", "cvt") and len(args) >= 2:
        return f"{args[0]} {args[1]}"
    if name in DATES:
        return date_text(args)
    if name in ("circa", "c."):
        return f"c. {args[0]}" if args else "c."
    if name in ("nbsp", "snd", "spaced ndash"):
        return " " if name == "nbsp" else " – "
    if name in ("ndash", "mdash"):
        return "–" if name == "ndash" else "—"
    if name in KEEP_TEXT and args:
        return args[-1]
    if name in ("val", "formatnum") and args:
        return args[0]
    return ""


def clean(wikitext):
    t = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>", "", wikitext, flags=re.S)
    for _ in range(3):
        t = re.sub(r"\{\{([^{}]*)\}\}", template, t)
    t = re.sub(r"\{\{[^{}]*$|^[^{}]*\}\}", "", t)
    t = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", t)
    t = re.sub(r"'{2,}|<[^>]+>", "", html.unescape(t))
    t = re.sub(r"\s+([,.;:])", r"\1", t)
    return re.sub(r"\s+", " ", t).strip()


def changed_lines(old_text, new_text):
    a, b = old_text.splitlines(), new_text.splitlines()
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(a=a, b=b, autojunk=False).get_opcodes():
        if op == "replace":
            out += [(clean(x), clean(y)) for x, y in zip(a[i1:i2], b[j1:j2])]
    return out


def sentence_pairs(old_line, new_line):
    split = lambda s: [x.strip() for x in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", s) if len(x.strip()) > 20]
    a, b = split(old_line), split(new_line)
    pairs = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(a=a, b=b).get_opcodes():
        if op == "replace":
            pairs += [(x, y) for x, y in zip(a[i1:i2], b[j1:j2]) if difflib.SequenceMatcher(a=x, b=y).ratio() > 0.6]
    return pairs


def numbers(s):
    return set(re.findall(r"\d[\d,.]*", s))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--titles", nargs="+", default=["Moscow", "Lionel Messi", "List of tallest buildings"])
    ap.add_argument("--start", default="2026-07-01")
    ap.add_argument("--end", default="2026-11-10")
    ap.add_argument("--max-revs", type=int, default=30)
    args = ap.parse_args()

    rows = []
    for title in args.titles:
        revs = revisions(title, args.start, args.end, args.max_revs)
        by_id = {r["revid"]: r for r in revs}
        kept = [r for r in revs if not set(r.get("tags", [])) & REVERT_TAGS and not r.get("user", "").lower().endswith("bot")]
        print(f"\n{title}: {len(revs)} revisions, {len(kept)} without reverts and bots")
        for r in kept:
            if not r.get("parentid"):
                continue
            parent = by_id.get(r["parentid"]) or revision(r["parentid"])
            by_id[r["parentid"]] = parent
            for old_line, new_line in changed_lines(text(parent), text(r)):
                for old_s, new_s in sentence_pairs(old_line, new_line):
                    rows.append({"title": title, "revid": r["revid"], "parentid": r["parentid"],
                                 "timestamp": r["timestamp"], "comment": r.get("comment", ""),
                                 "old": old_s, "new": new_s, "numbers_changed": numbers(old_s) != numbers(new_s)})

    out = os.path.join(HERE, "test_pairs.jsonl")
    with open(out, "w", encoding="utf-8") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)

    factual = [r for r in rows if r["numbers_changed"]]
    print(f"\nsentence pairs: {len(rows)}, with a changed number or date: {len(factual)}")
    for r in factual[:5]:
        print(f"\n[{r['title']}, {r['timestamp'][:10]}] {r['comment'][:80]}\n  OLD: {r['old'][:200]}\n  NEW: {r['new'][:200]}")
    print(f"\nsaved {out}")


if __name__ == "__main__":
    main()
