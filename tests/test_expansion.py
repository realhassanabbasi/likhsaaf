import re
import unittest

from likhsaaf import analyze
from tools.expand import NAMES, SUBJECTS, TIMES, generate, patterns


class ExpansionTests(unittest.TestCase):
    def test_slots_and_patterns(self):
        self.assertEqual(len(set(NAMES)), 50)
        self.assertEqual(len(list(patterns())), 50)
        for variants in zip(*TIMES):
            self.assertEqual(len(set(variants)), 40)
        for group in SUBJECTS.values():
            self.assertEqual(len(set(group.split("|"))), 10)

    def test_every_pattern_and_subject(self):
        seen = set()
        for row in generate("sample"):
            self.assertNotIn(row["id"], seen)
            seen.add(row["id"])
            for phrase in row["negations"]:
                self.assertIn(phrase, row["clean"])
            for form in ("clean", "natural", "abbreviated"):
                self.assertEqual(re.findall(r"\d+", row[form]), row["numbers"])
                found = analyze(row[form])["shield"]["negations"]
                self.assertEqual(len(found), len(row["negations"]), (row["id"], form))
        self.assertEqual(len(seen), 500)
