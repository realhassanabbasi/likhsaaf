"""Negation & constraint shield: extract what must survive into the prompt.

Negation is where models collapse on abbreviated Roman Urdu (35.42% in the
Dec 2026 eval). The shield pulls negations, numbers, names and dates out of
the (normalized) text into a protected list the wrapper repeats verbatim.
"""
import re

NEGATIONS = {"nahi", "na", "mat", "kabhi", "bilkul", "no", "not", "never",
             "don't", "dont", "cannot", "can't", "cant", "without", "baghair"}
# Strong negation heads that start a shield phrase.
NEG_HEADS = {"nahi", "na", "mat", "not", "never", "don't", "dont", "cannot",
             "can't", "cant"}
NUMBER = re.compile(r"\d+(?:[.,]\d+)?(?:\s*(?:am|pm|baje|rupay|rupees|rs|%))?",
                    re.IGNORECASE)
DATE_WORDS = {"kal", "aaj", "abhi", "subah", "shaam", "raat", "tomorrow",
              "today", "tonight", "monday", "tuesday", "wednesday", "thursday",
              "friday", "saturday", "sunday", "jumma", "hafta", "mahina"}
CONSTRAINT_HEADS = {"lekin", "magar", "but", "however", "sirf", "only"}
TOKEN = re.compile(r"[A-Za-z']+|\d+(?:[.,]\d+)?|[^\sA-Za-z'\d]")


def _words(text):
    return re.findall(r"[A-Za-z']+|\d+(?:[.,]\d+)?", text or "")


def shield(text):
    """Extract protected items from normalized text.

    Returns {negations: [phrase...], numbers: [...], names: [...],
             dates: [...], constraints: [clause...]}
    A negation phrase is the negation head plus up to 2 following words
    (e.g. "nahi karni", "na lage", "mat karna"), extended backwards one
    word when preceded by "bilkul/kabhi" (e.g. "bilkul na lage").
    """
    words = _words(text)
    low = [w.lower() for w in words]
    negations = []
    i = 0
    while i < len(words):
        if low[i] in NEG_HEADS:
            start = i
            if i > 0 and low[i - 1] in ("bilkul", "kabhi"):
                start = i - 1
            end = min(len(words), i + 3)
            # Cap at 2 words after the head; stop before conjunctions so
            # "na lage, aur ..." shields as "na lage", not "na lage aur".
            while end > i + 1 and low[end - 1] in ("aur", "and", "lekin",
                                                   "magar", "but", "phir"):
                end -= 1
            phrase = " ".join(words[start:end])
            if phrase.lower() not in [p.lower() for p in negations]:
                negations.append(phrase)
            i = end
        else:
            i += 1

    numbers = []
    for m in NUMBER.finditer(text or ""):
        val = m.group(0).strip()
        if val and val not in numbers:
            numbers.append(val)

    # Names: capitalized words; sentence-start counts too unless it is a
    # common English/Roman sentence opener.
    OPENERS = {"the", "please", "send", "cancel", "book", "order", "tell",
               "write", "transfer", "remind", "kal", "aaj", "mujhe", "mera",
               "main", "yeh", "woh", "agar", "jab", "subah", "raat"}
    names = []
    sentences = re.split(r"[.!?]\s+", text or "")
    for sent in sentences:
        toks = _words(sent)
        for idx, tok in enumerate(toks):
            if not tok[:1].isupper() or tok.lower() in DATE_WORDS:
                continue
            if idx == 0 and tok.lower() in OPENERS:
                continue
            if tok not in names:
                names.append(tok)

    dates = [w for w in words if w.lower() in DATE_WORDS]
    dates = list(dict.fromkeys(dates))

    constraints = []
    clauses = re.split(r"[,;]", text or "")
    for clause in clauses:
        cwords = [w.lower() for w in _words(clause)]
        if any(w in CONSTRAINT_HEADS for w in cwords):
            c = clause.strip()
            if c and c not in constraints:
                constraints.append(c)

    return {"negations": negations, "numbers": numbers, "names": names,
            "dates": dates, "constraints": constraints}
