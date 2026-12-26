"""Messy-spelling normalization: mujhy -> mujhe, nhi -> nahi, msg -> message."""
import json
import re
from functools import lru_cache
from pathlib import Path

_DATA = Path(__file__).parent / "data"
WORD = re.compile(r"[A-Za-z']+")
STRETCHED = re.compile(r"(.)\1{2,}")


@lru_cache(maxsize=1)
def _lexicon():
    variants = json.loads((_DATA / "variants.json").read_text(encoding="utf-8"))
    abbrev = json.loads((_DATA / "abbrev.json").read_text(encoding="utf-8"))
    merged = dict(abbrev)
    merged.update(variants)  # variants win on conflict (nhi->nahi, msg stays)
    return merged


def _collapse(word):
    """bohaaat -> bohat, theeeek -> theek (try collapsed form in lexicon)."""
    return STRETCHED.sub(r"\1\1", word)


def normalize(text, protected=None):
    """Normalize messy Roman Urdu/Hinglish spelling.

    protected: set of lowercase tokens never to touch (names etc.).
    Returns (normalized_text, changes) where changes is a diff list
    [{from, to}] in order of first appearance.
    """
    protected = {p.lower() for p in (protected or set())}
    lex = _lexicon()
    changes = []
    seen = set()

    def repl(m):
        word = m.group(0)
        low = word.lower()
        if low in protected:
            return word
        target = lex.get(low)
        if target is None:
            # bohaaat -> bohat (collapse to 1), theeeek -> thek -> theek (to 2)
            single = STRETCHED.sub(r"\1", low)
            double = _collapse(low)
            for cand in (single, double):
                if cand != low and cand in lex:
                    target = lex[cand]
                    break
            if target is None and single != low:
                target = single
        if target is None or target == low:
            return word
        if word[0].isupper():
            target = target[0].upper() + target[1:]
        if low not in seen:
            seen.add(low)
            changes.append({"from": word, "to": target})
        return target

    return WORD.sub(repl, text or ""), changes
