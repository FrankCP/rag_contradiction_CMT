import re

UNITS = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen " \
        "seventeen eighteen nineteen".split()
TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}
ORD = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8,
       "ninth": 9, "tenth": 10, "eleventh": 11, "twelfth": 12, "thirteenth": 13, "fourteenth": 14, "fifteenth": 15,
       "sixteenth": 16, "seventeenth": 17, "eighteenth": 18, "nineteenth": 19, "twentieth": 20}
MONTHS = {m: i for i, m in enumerate("january february march april may june july august september october november "
                                     "december".split(), 1)}
WORDS = {w: i for i, w in enumerate(UNITS)} | TENS
STOP = set("the a an of and or in on at to for with by from is was are were be been as that this it its his her "
           "their has have had which who also".split())

_M = "(" + "|".join(MONTHS) + ")"
_NUMWORD = r"\b(" + "|".join(TENS) + r")-(" + "|".join(UNITS[1:10]) + r")\b"


def _words_to_digits(s):
    s = re.sub(_NUMWORD, lambda m: str(TENS[m[1]] + UNITS.index(m[2])), s)
    s = re.sub(r"\b(" + "|".join(ORD) + r")\b", lambda m: str(ORD[m[1]]), s)
    s = re.sub(r"\b(" + "|".join(WORDS) + r")\b", lambda m: str(WORDS[m[1]]), s)
    return s


def _dates(s):
    s = re.sub(rf"\b(\d{{1,2}}) {_M},? (\d{{4}})\b", lambda m: f"{m[3]}-{MONTHS[m[2]]:02d}-{int(m[1]):02d}", s)
    s = re.sub(rf"\b{_M} (\d{{1,2}}),? (\d{{4}})\b", lambda m: f"{m[3]}-{MONTHS[m[1]]:02d}-{int(m[2]):02d}", s)
    s = re.sub(rf"\b{_M} (\d{{4}})\b", lambda m: f"{m[2]}-{MONTHS[m[1]]:02d}", s)
    return s


def norm_text(s):
    s = s.lower().replace("–", "-").replace("—", "-")
    s = _dates(_words_to_digits(s))
    s = re.sub(r"(?<=\d),(?=\d{3}\b)", "", s)
    s = re.sub(r"\b(\d+)(st|nd|rd|th)\b", r"\1", s)
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s.\-%]", " ", s)).strip()


def numbers(s):
    return sorted(re.findall(r"\d+(?:[.\-]\d+)*", norm_text(s)))


def words(s):
    return {w for w in re.findall(r"[a-z]+", norm_text(s)) if w not in STOP and len(w) > 1}


def names(s):
    return set(re.findall(r"\b[A-Z][a-z]+(?:\s[A-Z][a-z]+)*", s))


def value(v):
    v = re.sub(r"\b(no|none|zero)\b(?!\.)", "0", re.sub(r"\b(a single|single)\b", "1", str(v).lower()))
    n = numbers(v)
    return " ".join(n) if n else " ".join(sorted(words(str(v))))


def key(s):
    w = [x[:-1] if x.endswith("s") and len(x) > 3 else x for x in sorted(words(s))]
    return " ".join(w)