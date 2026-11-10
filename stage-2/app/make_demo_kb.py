import json
from collections import defaultdict

from . import config

MARKUP = ("|", "thumb", "Category:", "=", "*", "#", "DThis")


def usable(s):
    return len(s) > 30 and not s.startswith(MARKUP) and "||" not in s


def main():
    docs = defaultdict(lambda: {"sentences": []})
    for line in config.PAIRS_FILE.open(encoding="utf-8"):
        p = json.loads(line)
        if not (usable(p["old"]) and usable(p["new"])):
            continue
        for rev, text, date in ((p["parentid"], p["old"], f"before {p['timestamp'][:10]}"),
                                (p["revid"], p["new"], p["timestamp"][:10])):
            d = docs[(p["title"], rev)]
            d.update(title=f"{p['title']} (revision {rev})", date=date,
                     url=f"https://en.wikipedia.org/w/index.php?oldid={rev}")
            if text not in d["sentences"]:
                d["sentences"].append(text)
    config.DATA.mkdir(exist_ok=True)
    with config.KB_FILE.open("w", encoding="utf-8") as f:
        for (title, rev), d in docs.items():
            f.write(json.dumps({"id": f"{title}@{rev}", "title": d["title"], "url": d["url"], "date": d["date"],
                                "text": " ".join(d["sentences"])}, ensure_ascii=False) + "\n")
    print(f"saved {len(docs)} documents to {config.KB_FILE}")


if __name__ == "__main__":
    main()
