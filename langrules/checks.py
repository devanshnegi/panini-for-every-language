"""Check that numbers, dates, negation and names survived a translation or a rewrite. No AI.

"ok" means nothing was found missing. It does not mean the translation is right.
"""
import json
import os
import re
import unicodedata
from datetime import date
from functools import lru_cache
from pathlib import Path

from .home import HOME

DATA = HOME / "docs" / "data" / "negation.json"
RELIABLE, QUIET = 85, 10  # judge negation only where the word list found 85% of cases, with at most 10% false alarms
NUMBER = re.compile(r"\d+(?:[.,'’\u00a0\u202f ]\d{2,3}(?!\d))*(?:[.,]\d+)?")
DATES = re.compile(r"(?<![\d.,])(\d{4}|\d{1,2})([-/.])(\d{1,2})\2(\d{4}|\d{1,2})(?![\d])")
# Written by hand and shared with the web page. "billion" has two values because it means a million million in German.
_TABLES = json.loads((HOME / "docs" / "data" / "measures.js").read_text(encoding="utf-8")[9:].rstrip()[:-2])
SIZES, MONEY, UNITS, WORDS = _TABLES["sizes"], _TABLES["money"], _TABLES["units"], _TABLES["number_words"]
CJK_SIZE = re.compile("[万萬億亿만억천]|백만|십억|พัน|ล้าน")
NO_SPACES = re.compile(r"[\u0e00-\u0eff\u1000-\u109f\u1780-\u17ff\u3040-\u30ff\u3400-\u9fff]")


@lru_cache(maxsize=1)
def negation_data():
    return json.loads(Path(os.environ.get("LANGRULES_NEGATION", DATA)).read_text(encoding="utf-8"))


def digits(text):
    """Write every digit as 0-9, whatever script it came in."""
    text = unicodedata.normalize("NFC", str(text)).replace("٫", ".").replace("٬", ",")
    return "".join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in text)


def has_word(text, words):
    text = unicodedata.normalize("NFC", str(text)).lower().replace("’", "'")
    for w in words:
        w = unicodedata.normalize("NFC", w).lower().replace("’", "'")
        left = "" if NO_SPACES.search(w) or "'" in w[:2] and w != "n'" else r"(?<!\w)"
        right = "" if NO_SPACES.search(w) or w.endswith(("'", "-")) else r"(?!\w)"
        if re.search(left + re.escape(w) + right, text):
            return True
    return False


def values(token):
    """Every value a written number could have: 1.200 is 1200 or 1.2, depending on the country."""
    token = re.sub(r"['’\u00a0\u202f ]", "", token)
    out = set()
    if not re.search(r"[.,]", token):
        return {float(token)}
    if re.fullmatch(r"\d{1,3}([.,])\d{3}(\1\d{3})*|\d{1,2}(,\d{2})*,\d{3}", token):
        out.add(float(re.sub(r"[.,]", "", token)))
    whole, sep, part = re.match(r"(.*)([.,])(\d+)$", token).groups()
    if sep not in whole:
        out.add(float(re.sub(r"[.,]", "", whole) + "." + part))
    return out or {float(re.sub(r"[.,]", "", token))}


def real_dates(text):
    """Each date as the set of days it could mean."""
    out = []
    for m in DATES.finditer(digits(text)):
        a, b, c = (int(m.group(i)) for i in (1, 3, 4))
        tries = [(a, b, c)] if a > 31 else [(c + 2000 if c < 100 else c, b, a), (c + 2000 if c < 100 else c, a, b)]
        found = set()
        for y, mo, d in tries:
            try:
                found.add(date(y, mo, d))
            except ValueError:
                pass
        if found:
            out.append((m.group(), found))
    return out


def numbers(text):
    """Each number with its possible values. A size word after it counts: 5 lakh is 500000."""
    out, text = [], DATES.sub(" ", digits(text))
    for m in NUMBER.finditer(text):
        size = re.match(r"[ \u00a0-]?([^\W\d_][^\s\d.,;:!?()/]*)", text[m.end():])
        word = size and size.group(1)
        if word and word.lower() not in SIZES and CJK_SIZE.match(word):
            word = CJK_SIZE.match(word).group()
        times = SIZES.get(word.lower()) if word else None
        out.append((m.group() + (" " + word if times else ""), {round(v * t, 6) for v in values(m.group()) for t in times} if times else values(m.group())))
    return out


def spelled(text):
    """Numbers an English text writes in words, months and Roman numerals. 1990s can also be 90."""
    text = unicodedata.normalize("NFC", str(text))
    words = re.findall(r"[^\W\d_]+", text)
    out = [float(WORDS[w] if w in WORDS else WORDS[w.lower()]) for w in words if w in WORDS or w.lower() in WORDS and w.lower() not in ("may", "march", "august")]
    out += [a + b for a, b in zip(out, out[1:]) if a in range(20, 91, 10) and b < 10] + [float(y) for y in re.findall(r"\b1\d(\d0)s", text)]
    return set(out)


def measures(text):
    """Currencies and units written next to a number."""
    text, found = DATES.sub(" ", digits(text)).lower(), set()
    for m in NUMBER.finditer(text):
        before = re.search(r"(us\$|[$€£₹]|[^\W\d_]+)\.?\s?$", text[:m.start()])
        after = re.findall(r"[$€£₹%]|[^\s\d.,;:!?()/$€£₹%]+", re.split(r"[.;:!?\n]\s|\d", text[m.end():])[0])[:2]
        if before and before.group(1) in MONEY:
            found.add(MONEY[before.group(1)])
        for i, w in enumerate(after):
            if i == 0 or after[0] in SIZES:
                found |= {x[w] for x in (MONEY, UNITS) if w in x}
    return found


def match(first, second):
    left, lost = list(second), []
    for word, options in first:
        hit = next((x for x in left if x[1] & options), None)
        left.remove(hit) if hit else lost.append(word)
    return lost, [w for w, _ in left]


def names(text):
    """Words with an inner or repeated capital, or a capital away from the start of a sentence. Latin script only."""
    out = []
    for m in re.finditer(r"(?<![\w'’])[A-ZÀ-ÖØ-Þ][\w-]*[^\W\d_]", text):
        before = text[:m.start()].rstrip(" \"“‘('")
        if m.group() != "I" and before and before[-1] not in ".!?:\n":
            out.append(m.group())
    return list(dict.fromkeys(out))


SAYS = {"limit": ("at least", "at most"), "amount": ("more than", "less than"), "time": ("before", "after"), "direction": ("an increase", "a decrease")}


def opposites(text, language):
    """Which side of each pair of opposites a text uses: {"time": {0}} means before. Only a few languages have lists."""
    out, text = {}, " ".join(unicodedata.normalize("NFC", str(text)).split())
    for pair, lists in _TABLES["opposites"].items():
        if language in lists:
            out[pair] = {i for i, words in enumerate(lists[language]) if has_word(text, words)}
            if pair == "limit":  # so that "कम से कम" (at least) is not read again as "less than"
                for w in sum(lists[language], []):
                    text = re.sub(re.escape(unicodedata.normalize("NFC", w)), " ", text, flags=re.I)
    return out


def check(source, target, source_language="", target_language=""):
    """Compare a text with its translation. Results: ok, review (a person should look) or cannot judge."""
    rows = []
    add = lambda part, result, why: rows.append({"part": part, "result": result, "why": why})
    for part, read in (("numbers", numbers), ("dates", real_dates)):
        a, b = read(source), read(target)
        if not a and not b:
            continue
        lost, new = match(a, b)
        if part == "numbers":  # a number in one text may be written in words in the other; only English words are known
            lost, new = ([w for w in side if not any(v & spelled(other) for t, v in read_ if t == w)] for side, read_, other in ((lost, a, target), (new, b, source)))
        if lost or new:
            add(part, "review", "; ".join(filter(None, [lost and "Not found in the translation: " + ", ".join(lost), new and "Only in the translation: " + ", ".join(new)])) + ". It may be written in words.")
        elif part == "dates" and any(len(x[1]) > 1 for x in a + b):
            add(part, "review", "The date is present, but day and month could be swapped. Write the month as a word.")
        else:
            add(part, "ok", f"All {len(a)} found.")
    a, b = measures(source), measures(target)
    if a and b and (a == b or a - b and b - a):
        add("money and units", "ok" if a == b else "review", "Same on both sides: " + ", ".join(sorted(a)) + "." if a == b else f"The source has {', '.join(sorted(a))}. The translation has {', '.join(sorted(b))}. If this was converted on purpose, check the amount.")
    elif a or b:
        add("money and units", "cannot judge", f"Found only in the {'source' if a - b else 'translation'}: {', '.join(sorted(a ^ b))}. The other text may use a word that is not on our list.")
    data, seen = negation_data(), {}
    for side, text, lang in (("source", source, source_language), ("translation", target, target_language)):
        d = data.get(lang)
        if d and d["false_alarms"] is not None:
            found = has_word(text, d["words"])
            seen[side] = found if (d["false_alarms"] <= QUIET if found else d["found"] >= RELIABLE) else None
        else:
            seen[side] = None
    if None in seen.values():
        add("negation", "cannot judge", "There is no reliable enough list of negation words for " + " or ".join(k for k, v in seen.items() if v is None) + " here.")
    elif seen["source"] != seen["translation"] and has_word(source if seen["translation"] else target, _TABLES["other_ways_to_say_no"].get(source_language if seen["translation"] else target_language, [])):
        add("negation", "cannot judge", "One text uses a plain negation word. The other may say it another way, such as never, without or fail.")
    elif seen["source"] != seen["translation"]:
        add("negation", "review", f"A negation word was found only in the {'source' if seen['source'] else 'translation'}. The meaning may be reversed, or it may be expressed another way.")
    else:
        add("negation", "ok", "Negation words are in both texts." if seen["source"] else "Neither text has a negation word from the lists.")
    ours, theirs = opposites(source, source_language), opposites(target, target_language)
    for pair in ours:
        if pair in theirs and len(ours[pair]) == len(theirs[pair]) == 1:
            a, b = (SAYS[pair][min(x[pair])] for x in (ours, theirs))
            add("opposites", "ok" if a == b else "review", f"Both say “{a}”." if a == b else f"The source says “{a}”. The translation seems to say “{b}”.")
    known = names(source)
    if known:
        latin = lambda t: sum(c.isalpha() and "LATIN" in unicodedata.name(c, "") for c in t) > sum(c.isalpha() for c in t) / 2
        low = unicodedata.normalize("NFC", target).casefold()
        lost = [n for n in known if n.casefold() not in low]
        if not lost:
            add("names", "ok", "Found: " + ", ".join(known) + ".")
        else:
            add("names", "review" if latin(target) else "cannot judge", "Not found as spelled: " + ", ".join(lost) + (". Some names are translated." if latin(target) else ". The translation uses another script."))
    return {"checks": rows, "needs_review": any(r["result"] == "review" for r in rows), "not_checked": ["comparisons, except more than, at least, before and increase with their opposites, in 8 languages", "word choice", "tone", "idiom", "whether the translation is natural"]}
