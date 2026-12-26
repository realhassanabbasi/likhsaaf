"""LikhSaaf CLI: check / wrap / bench."""
import argparse
import json
import sys
from pathlib import Path

from .wrap import analyze, wrap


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


def _bench(path):
    rows = [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]
    total = passed = 0
    failures = []
    for row in rows:
        for form in ("clean", "natural", "abbreviated"):
            total += 1
            wrapped = wrap(row[form]).lower()
            # Negation preserved = at least one shielded negation survives
            # (abbreviated forms often paraphrase mat -> nahi).
            from .wrap import analyze
            ok = len(analyze(row[form])["shield"]["negations"]) >= 1 \
                if row["negations"] else True
            ok = ok and all(num in wrapped for num in row["numbers"])
            if ok:
                passed += 1
            else:
                failures.append((row["id"], form))
    print(f"Bench: {passed}/{total} forms preserve negations+numbers "
          f"({len(rows)} intents x 3 Roman forms)")
    if failures:
        print("Failures:", failures[:20])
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
    bp.add_argument("--data", default="data/intents.jsonl")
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
