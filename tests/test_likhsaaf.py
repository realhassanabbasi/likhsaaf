import json
import unittest
from pathlib import Path

from likhsaaf import analyze, detect, estimate, normalize, shield, wrap
from likhsaaf.cli import main

HERO = ("mujhy kal wali meeting cancel krni hai, boss ko msg bhej do "
        "lekin rude bilkul na lage, aur salary wali baat mention nhi krni")
ROOT = Path(__file__).resolve().parent.parent


class TestDetect(unittest.TestCase):
    def test_hero_is_roman_urdu_code_mixed(self):
        d = detect(HERO)
        self.assertEqual(d["language"], "roman_urdu")
        self.assertTrue(d["code_mixed"])

    def test_english(self):
        self.assertEqual(detect("Please send the file before the meeting")["language"],
                         "english")

    def test_urdu_script(self):
        self.assertEqual(detect("مجھے کل میٹنگ منسوخ کرنی ہے")["language"],
                         "urdu_script")

    def test_empty(self):
        self.assertEqual(detect("")["language"], "unknown")

    def test_spans_cover_tokens(self):
        d = detect("mujhy meeting cancel krni hai")
        self.assertTrue(d["spans"])
        self.assertIn("roman", [s["label"] for s in d["spans"]])


class TestNormalize(unittest.TestCase):
    def test_hero_spellings(self):
        out, changes = normalize(HERO)
        self.assertIn("mujhe", out)
        self.assertIn("karni", out)
        self.assertIn("message", out)
        self.assertIn("nahi", out)
        self.assertNotIn("mujhy", out)
        self.assertNotIn("nhi", out)
        self.assertTrue(changes)

    def test_abbreviations(self):
        out, _ = normalize("plz msg bhej do asap")
        self.assertIn("please", out)
        self.assertIn("message", out)

    def test_stretched_letters(self):
        out, _ = normalize("bohaaat acha hai")
        self.assertIn("bahut", out)  # bohat is a variant of canonical bahut

    def test_protected_names_untouched(self):
        out, _ = normalize("Nhi ko msg bhej do", protected={"nhi"})
        self.assertIn("Nhi", out)

    def test_capitalization_kept(self):
        out, _ = normalize("Mujhy kal aana hai")
        self.assertTrue(out.startswith("Mujhe"))


class TestShield(unittest.TestCase):
    def test_hero_two_negations(self):
        a = analyze(HERO)
        negs = a["shield"]["negations"]
        self.assertEqual(len(negs), 2, negs)
        self.assertTrue(any("na lage" in n for n in negs))
        self.assertTrue(any("nahi karni" in n for n in negs))

    def test_numbers_and_names(self):
        s = shield("Ali ko 5000 rupay 5 baje bhej do, mat bhoolna")
        self.assertIn("5000 rupay", s["numbers"])
        self.assertIn("Ali", s["names"])
        self.assertTrue(any("mat" in n for n in s["negations"]))

    def test_constraint_clause(self):
        s = shield("meeting cancel karo, lekin rude na lage")
        self.assertTrue(s["constraints"])


class TestWrap(unittest.TestCase):
    def test_wrap_contains_shield_and_reply_rule(self):
        out = wrap(HERO)
        self.assertIn("Protected", out)
        self.assertIn("na lage", out)
        self.assertIn("nahi karni", out)
        self.assertIn("Roman Urdu", out)

    def test_no_normalize_keeps_original(self):
        out = wrap(HERO, do_normalize=False)
        self.assertIn("mujhy", out)
        self.assertIn("Protected", out)


class TestTokens(unittest.TestCase):
    def test_urdu_script_costs_more(self):
        e = estimate("mujhe kal meeting cancel karni hai")
        self.assertGreater(e["estimates"]["urdu_script"],
                           e["estimates"]["english"])
        self.assertIn("Estimate", e["note"])


class TestDatasetBench(unittest.TestCase):
    def test_intents_preserve_negations_and_numbers(self):
        rows = [json.loads(l) for l in
                (ROOT / "data" / "intents.jsonl").read_text(encoding="utf-8").splitlines()
                if l.strip()]
        self.assertGreaterEqual(len(rows), 100)
        for row in rows:
            for form in ("clean", "natural", "abbreviated"):
                wrapped = wrap(row[form]).lower()
                if row["negations"]:
                    # Abbreviated forms paraphrase mat -> nahi; what must
                    # survive is each occurrence, including repeated phrases.
                    self.assertGreaterEqual(
                        len(analyze(row[form])["shield"]["negations"]), len(row["negations"]),
                        f"intent {row['id']} {form}")
                for num in row["numbers"]:
                    self.assertIn(num, wrapped,
                                  f"intent {row['id']} {form}: {num}")


class TestCLI(unittest.TestCase):
    def test_check_and_wrap_exit_zero(self):
        self.assertEqual(main(["check", HERO]), 0)
        self.assertEqual(main(["wrap", HERO]), 0)
        self.assertEqual(main(["check", "--json", HERO]), 0)

    def test_bench_exit_zero(self):
        self.assertEqual(main(["bench", "--data",
                               str(ROOT / "data" / "intents.jsonl")]), 0)


if __name__ == "__main__":
    unittest.main()
