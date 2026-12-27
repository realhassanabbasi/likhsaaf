"""Run from the project root using python -m evaluation.score, or against an installed wheel."""
import csv
import json
from collections import Counter
from pathlib import Path

from likhsaaf import __version__, analyze, detect

HERE = Path(__file__).resolve().parent
ROMAN = {"hinglish", "roman_urdu"}


def report(label, scores):
    n = len(scores)
    print(f"{label}: {sum(scores)}/{n} ({100 * sum(scores) / n:.1f}%)")


def main():
    print("LikhSaaf", __version__)
    with (HERE.parent / "data" / "intents.jsonl").open(encoding="utf-8") as stream:
        rows = [json.loads(line) for line in stream if line.strip()]
    combined = []
    for key in ("english", "clean", "natural", "abbreviated"):
        expected = {"english"} if key == "english" else ROMAN
        scores = [detect(r[key])["language"] in expected for r in rows]
        report(key, scores)
        combined.extend(scores)
    report("Original routing", combined)
    counts, routing, joint = [], [], []
    errors = Counter()
    with (HERE / "challenge.tsv").open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            a = analyze(row["text"])
            expected = ROMAN if row["language"] == "roman" else {"english"}
            language = a["detection"]["language"]
            good_route = language in expected
            good_count = len(a["shield"]["negations"]) == int(row["negations"])
            routing.append(good_route)
            counts.append(good_count)
            joint.append(good_route and good_count)
            if not good_route:
                errors[(row["language"], language)] += 1
    report("Challenge routing", routing)
    report("Challenge exact negation count", counts)
    report("Challenge both correct", joint)
    print("Routing errors (expected, predicted):", dict(errors))


if __name__ == "__main__":
    main()
