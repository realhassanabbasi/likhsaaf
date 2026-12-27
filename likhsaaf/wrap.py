"""Wrap a messy message into a prompt the model cannot misread."""
from .detect import detect
from .normalize import normalize
from .shield import shield
from .tokens import estimate

PROTECTED_HEADER = "Protected (do not drop or reverse any of these):"
NEGATION_LABEL = "Negations that MUST be honoured: "
NUMBER_LABEL = "Numbers/times that must not change: "

REPLY_RULES = {
    "roman_urdu": "Reply in Roman Urdu (Urdu written in English letters), "
                  "the same script the user used. Do not switch to Urdu script or English.",
    "hinglish": "Reply in Hinglish (Hindi/Urdu written in English letters), "
                "the same script the user used.",
    "urdu_script": "Reply in Urdu script, the same script the user used.",
    "devanagari": "Reply in Devanagari Hindi, the same script the user used.",
    "english": "Reply in English.",
    "mixed": "Reply in the same mix of languages/scripts the user used.",
    "unknown": "Reply in the same language and script the user used.",
}


def analyze(text, do_normalize=True):
    """Full pipeline: detect -> shield(names) -> normalize -> shield -> tokens."""
    det = detect(text)
    pre = shield(text)
    protected = set(pre["names"])
    if do_normalize:
        normalized, changes = normalize(text, protected=protected)
    else:
        normalized, changes = text, []
    sh = shield(normalized)
    # Names from the original survive even if normalization touched case.
    for name in pre["names"]:
        if name not in sh["names"]:
            sh["names"].append(name)
    return {"original": text, "normalized": normalized, "changes": changes,
            "detection": det, "shield": sh, "tokens": estimate(normalized)}


def wrap(text, do_normalize=True):
    """Return a ready-to-send prompt string."""
    a = analyze(text, do_normalize=do_normalize)
    lang = a["detection"]["language"]
    sh = a["shield"]
    lines = [
        "The user wrote in Roman Urdu/Hinglish chat spelling. "
        "Read their message carefully — negations and constraints below are mandatory.",
        "",
        "User message (spelling cleaned):",
        a["normalized"],
    ]
    protected = []
    if sh["negations"]:
        protected.append(NEGATION_LABEL
                         + "; ".join(f'"{n}"' for n in sh["negations"]))
    if sh["numbers"]:
        protected.append(NUMBER_LABEL
                         + ", ".join(sh["numbers"]))
    if sh["names"]:
        protected.append("Names that must not change: " + ", ".join(sh["names"]))
    if sh["constraints"]:
        protected.append("Constraints: " + " | ".join(sh["constraints"]))
    if protected:
        lines += ["", PROTECTED_HEADER]
        lines += [f"- {p}" for p in protected]
    lines += ["", REPLY_RULES.get(lang, REPLY_RULES["unknown"])]
    return "\n".join(lines)
