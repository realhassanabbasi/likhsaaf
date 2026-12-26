"""Token-cost estimates per script (labelled estimates, not exact counts).

Measured Dec 2026 (o200k, same meaning): Urdu script ~1.52x English tokens,
Hindi (Devanagari) ~2.65x. Roman-script Urdu/Hinglish sits near English.
Base estimator: ~4 chars/token for English-like Roman text.
"""

MULTIPLIERS = {"english": 1.0, "roman_urdu": 1.1, "hinglish": 1.1,
               "urdu_script": 1.52, "devanagari": 2.65}


def estimate(text):
    """Estimated tokens if this message were written in each script."""
    chars = max(len(text or ""), 1)
    base = chars / 4.0
    out = {k: max(1, round(base * v)) for k, v in MULTIPLIERS.items()}
    cheapest = min(out, key=out.get)
    return {
        "estimates": out,
        "cheapest": cheapest,
        "note": "Estimate only (~4 chars/token base; Urdu script 1.52x, "
                "Devanagari 2.65x vs English, measured Dec 2026 on o200k). "
                "Roman script is usually the cheapest way to prompt.",
    }
