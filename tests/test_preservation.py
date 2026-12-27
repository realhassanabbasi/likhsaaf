import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from likhsaaf import analyze, detect, normalize, shield, wrap
from likhsaaf.cli import DEFAULT_DATA, main

ROOT = Path(__file__).resolve().parents[1]


def fixture(**overrides):
    row = {
        "id": "case-7", "english": "Do not call or message at 5",
        "clean": "5 baje call mat karna, message mat karna",
        "natural": "5 bje call mt krna, msg mt krna",
        "abbreviated": "5 bjy call nhi krni, msg nhi krna",
        "negations": ["mat karna", "mat karna"], "numbers": ["5"],
    }
    row.update(overrides)
    return json.dumps(row, ensure_ascii=False) + "\n"


class BenchTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(temp.name)
        Path("data").mkdir()
        self.local = Path("data/intents.jsonl")
        self.local.write_text(fixture(natural="5 bje call mt krna"), encoding="utf-8")

    def bench(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            status = main(["bench", *args])
        return status, out.getvalue(), err.getvalue()

    def test_bundled_copy_matches_source(self):
        self.assertEqual(DEFAULT_DATA.read_bytes(), (ROOT / self.local).read_bytes())

    def test_default_ignores_cwd_and_explicit_path_uses_it(self):
        status, out, _ = self.bench()
        self.assertEqual(status, 0)
        count = 3 * sum(bool(line.strip()) for line in DEFAULT_DATA.read_bytes().splitlines())
        self.assertIn(f"{count}/{count}", out)
        status, out, _ = self.bench("--data", str(self.local))
        self.assertEqual(status, 1)
        self.assertIn("2/3", out)
        self.assertIn("('case-7', 'natural')", out)

    def test_paraphrases_and_repeated_phrases_pass(self):
        self.local.write_text("\n" + fixture(), encoding="utf-8")
        status, out, _ = self.bench("--data", str(self.local.resolve()))
        self.assertEqual(status, 0)
        self.assertIn("3/3", out)

    def test_unannotated_negations_do_not_require_a_shield(self):
        self.local.write_text(fixture(clean="5 baje", natural="5 bje",
                                      abbreviated="5 bjy", negations=[]), encoding="utf-8")
        self.assertEqual(self.bench("--data", str(self.local))[0], 0)

    def test_reject_numeric_substrings(self):
        self.local.write_text(fixture(clean="15 baje mat aana, mat jana",
                                      natural="5.5 bje mt ana, mt jana"), encoding="utf-8")
        status, out, _ = self.bench("--data", str(self.local))
        self.assertEqual(status, 1)
        self.assertIn("1/3", out)

    def test_message_text_alone_cannot_pass(self):
        self.local.write_text(fixture(), encoding="utf-8")
        for label in ("- Negations", "- Numbers"):
            def drop_line(text):
                return "\n".join(line for line in wrap(text).splitlines()
                                 if not line.startswith(label))
            with self.subTest(label=label), patch("likhsaaf.cli.wrap", side_effect=drop_line):
                status, out, _ = self.bench("--data", str(self.local))
                self.assertEqual(status, 1)
                self.assertIn("0/3", out)

    def test_missing_empty_and_invalid_inputs_fail_cleanly(self):
        self.local.unlink()
        for content in (None, "", "{", "{}", fixture(clean="")):
            if content is not None:
                self.local.write_text(content, encoding="utf-8")
            status, _, err = self.bench("--data", str(self.local))
            self.assertEqual(status, 2)
            self.assertIn(str(self.local), err)
            self.assertNotIn("Traceback", err)


class GuardTests(unittest.TestCase):
    def test_original_intent_six(self):
        text = "3 pizza order kro lkn spicy blkul nhi, bchy nhi khayengy"
        self.assertEqual(analyze(text)["shield"]["negations"],
                         ["bilkul nahi", "nahi khayenge"])

    def test_adjacent_and_repeated_heads(self):
        self.assertEqual(shield("na chai na coffee")["negations"], ["na chai", "na coffee"])
        self.assertEqual(shield("mat karna; mat karna")["negations"], ["mat karna"] * 2)
        self.assertEqual(shield("mat jao aur bilkul na aana")["negations"],
                         ["mat jao", "bilkul na aana"])

    def test_no_normalization_still_protects_aliases(self):
        text = "NHI bhejna, mt btana"
        a = analyze(text, do_normalize=False)
        self.assertEqual(a["normalized"], text)
        self.assertEqual(a["shield"]["negations"], ["NHI bhejna", "mt btana"])

    def test_negatives_and_false_friends(self):
        self.assertEqual(analyze("no sugar, don’t add milk")["shield"]["negations"],
                         ["no sugar", "don’t add milk"])
        self.assertFalse(shield("Roll no. 12, yoga mat")["negations"])
        self.assertEqual(normalize("krna krne krni")[0], "karna karne karni")
        self.assertEqual(normalize("send us the file in time")[0], "send us the file in time")

    def test_code_mixed_and_empty(self):
        self.assertIn(detect("report ko 8 bje sy phle bhj do")["language"],
                      ("roman_urdu", "hinglish"))
        self.assertFalse(detect("")["code_mixed"])
        self.assertEqual(detect("Please go to the main gate")["language"], "english")


if __name__ == "__main__":
    unittest.main()
