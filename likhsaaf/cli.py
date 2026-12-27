"""LikhSaaf CLI: check / wrap / bench."""
import argparse
import json
import re
import sys
from pathlib import Path

from .wrap import NEGATION_LABEL, NUMBER_LABEL, PROTECTED_HEADER, analyze, wrap


def _print_check(a):
    det, sh = a["detection"], a["shield"]
    print(f"Language: {det['language']} (script: {det['script']}"
          f"{', code-mixed' if det['code_mixed'] else ''})")
    print(f"Original:   {a['original']}")
    print(f"Normalized: {a['normalized']}")
    if a["changes"]:
        print("Changes:    " + ", ".join(f"{c['from']}->{c['to']}"
                                        for c in a["changes"]))
    if sh["negations"]:
        print(f"Negation shields ({len(sh['negations'])}): "
              + "; ".join(f'"{n}"' for n in sh["negations"]))
    if sh["numbers"]:
        print("Numbers:    " + ", ".join(sh["numbers"]))
    if sh["names"]:
        print("Names:      " + ", ".join(sh["names"]))
    if sh["constraints"]:
        print("Constraints: " + " | ".join(sh["constraints"]))
    est = a["tokens"]["estimates"]
    print("Token estimate (approx): "
          + ", ".join(f"{k}={v}" for k, v in est.items())
          + f"  -> cheapest: {a['tokens']['cheapest']}")


DEFAULT_DATA = Path(__file__).resolve().parent / "data" / "intents.jsonl"
FORMS = ("clean", "natural", "abbreviated")
NUMERIC = re.compile(r"\d+(?:[.,]\d+)*")


def _preserved(row, form):
    text = row[form]
    sh = analyze(text)["shield"]
    # Count occurrences, including repeated prohibitions. A paraphrase like
    # "mat karna" -> "nahi karni" need not use the same words.
    phrases = sh["negations"]
    if len(phrases) < len(row["negations"]):
        return False

    # Check the rendered protection, not just the message echoed above it.
    block = wrap(text).rpartition("\n" + PROTECTED_HEADER + "\n")[2]
    lines = block.splitlines()
    if phrases:
        expected = NEGATION_LABEL + "; ".join(f'"{p}"' for p in phrases)
        if "- " + expected not in lines:
            return False
    if row["numbers"]:
        numbers = ", ".join(sh["numbers"])
        if "- " + NUMBER_LABEL + numbers not in lines:
            return False
        values = set(NUMERIC.findall(numbers))
        for number in row["numbers"]:
            literal = str(number)
            if NUMERIC.fullmatch(literal):
                if literal not in values:
                    return False
            elif literal.lower() not in {n.lower() for n in sh["numbers"]}:
                return False
    return True


def _bench(path=None):
    path = DEFAULT_DATA if path is None else Path(path)
    total = intents = passed = 0
    failures = []
    lineno = 0
    try:
        with path.open(encoding="utf-8") as stream:
            for lineno, line in enumerate(stream, 1):
                if not line.strip():
                    continue
                row = json.loads(line)
                if not isinstance(row, dict) or "id" not in row:
                    raise ValueError("expected an intent object with an id")
                if not all(isinstance(row.get(k), list) for k in ("negations", "numbers")):
                    raise ValueError("negations and numbers must be lists")
                intents += 1
                for form in FORMS:
                    if not isinstance(row.get(form), str) or not row[form].strip():
                        raise ValueError(f"missing or empty {form} text")
                    total += 1
                    if _preserved(row, form):
                        passed += 1
                    elif len(failures) < 20:
                        failures.append((row["id"], form))
        if not intents:
            raise ValueError("empty dataset")
    except (OSError, ValueError) as exc:
        print(f"bench: {path}:{lineno}: {exc}", file=sys.stderr)
        return 2
    print(f"Bench: {passed}/{total} forms preserve negations+numbers "
          f"({intents} intents x 3 Roman forms)")
    if failures:
        print("Failures:", failures)
    return 0 if passed == total else 1


def main(argv=None):
    p = argparse.ArgumentParser(prog="likhsaaf",
        description="AI ko humari wali typing samjhao — Roman Urdu/Hinglish guard for LLMs.")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, help_ in (("check", "detect + normalize + shield report"),
                        ("wrap", "print a ready-to-send wrapped prompt")):
        sp = sub.add_parser(name, help=help_)
        sp.add_argument("text", nargs="+", help="the chat message")
        sp.add_argument("--json", action="store_true")
        sp.add_argument("--no-normalize", action="store_true",
                        help="keep original spelling, shield only")
    bp = sub.add_parser("bench", help="run the intents preservation bench")
    bp.add_argument("--data", type=Path, help="use a custom JSONL file instead of bundled intents")
    args = p.parse_args(argv)

    if args.cmd == "bench":
        return _bench(args.data)
    text = " ".join(args.text)
    if args.cmd == "check":
        a = analyze(text, do_normalize=not args.no_normalize)
        if args.json:
            print(json.dumps(a, ensure_ascii=False, indent=2))
        else:
            _print_check(a)
        return 0
    out = wrap(text, do_normalize=not args.no_normalize)
    if args.json:
        print(json.dumps({"wrapped": out}, ensure_ascii=False, indent=2))
    else:
        print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
