"""Negation & constraint shield: extract what must survive into the prompt.

Negation is where models collapse on abbreviated Roman Urdu (35.42% in the
Dec 2026 eval). The shield pulls negations, numbers, names and dates out of
the (normalized) text into a protected list the wrapper repeats verbatim.
"""
import re

from .normalize import _lexicon

NEG_HEADS = {
    "nahi", "na", "mat", "bina", "baghair", "without", "no", "not", "never",
    "don't", "dont", "cannot", "can't", "cant", "won't", "wouldn't", "shouldn't",
    "isn't", "wasn't", "aren't", "didn't", "doesn't", "couldn't", "mustn't",
}
INTENSIFIERS = {"bilkul", "kabhi"}
CONNECTORS = {"aur", "and", "lekin", "magar", "but", "phir", "ya", "or"}
WORD = re.compile(r"[A-Za-z]+(?:['’][A-Za-z]+)*|\d+(?:[.,]\d+)*")
BREAK = re.compile(r"[,;:!?،۔.\n]")
NUMBER = re.compile(r"\d+(?:[.,]\d+)*(?:[ \t]*(?:(?:am|pm|baje|rupay|rupees|rs)\b|%))?",
                    re.IGNORECASE)
DATE_WORDS = {"kal", "aaj", "abhi", "subah", "shaam", "raat", "tomorrow",
              "today", "tonight", "monday", "tuesday", "wednesday", "thursday",
              "friday", "saturday", "sunday", "jumma", "hafta", "mahina"}
CONSTRAINT_HEADS = {"lekin", "magar", "but", "however", "sirf", "only"}


def _words(text):
    return WORD.findall(text or "")


def _negations(text):
    # Keep offsets to avoid swallowing the next clause or an adjacent head.
    tokens = list(WORD.finditer(text))
    lex = _lexicon()
    words = [t.group().lower().replace("’", "'") for t in tokens]
    heads = [w in NEG_HEADS or lex.get(w) in NEG_HEADS for w in words]
    phrases = []

    def separated(i):
        return BREAK.search(text, tokens[i - 1].end(), tokens[i].start())

    for i, head in enumerate(heads):
        if not head:
            continue
        if words[i] == "mat" and i and words[i - 1] in {"yoga", "floor", "door", "bath"}:
            continue
        if words[i] == "no" and i + 1 < len(words) and words[i + 1].isdigit() and i and (
                words[i - 1] in {"order", "roll", "room", "invoice", "ticket", "serial"}):
            continue
        start = i
        if i and words[i - 1] in INTENSIFIERS and not separated(i):
            start -= 1
        end = i + 1
        while end < min(len(tokens), i + 3):
            if heads[end] or words[end] in CONNECTORS or separated(end):
                break
            if words[end] in INTENSIFIERS and end + 1 < len(tokens) and heads[end + 1]:
                break
            end += 1
        # Two identical imperatives in separate clauses are two occurrences.
        phrases.append(" ".join(t.group() for t in tokens[start:end]))
    return phrases


def shield(text):
    """Extract protected items from normalized text.

    Returns {negations: [phrase...], numbers: [...], names: [...],
             dates: [...], constraints: [clause...]}
    A negation phrase is the negation head plus up to 2 following words
    (e.g. "nahi karni", "na lage", "mat karna"), extended backwards one
    word when preceded by "bilkul/kabhi" (e.g. "bilkul na lage").
    """
    words = _words(text)
    negations = _negations(text or "")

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
            if tok.lower() in NEG_HEADS or _lexicon().get(tok.lower()) in NEG_HEADS:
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
