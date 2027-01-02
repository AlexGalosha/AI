"""Unit tests for the conservative morphology reader."""
import unittest

from kircher.reader import VoynichReader


class ReaderTests(unittest.TestCase):
    def setUp(self):
        self.reader = VoynichReader()

    def test_single_root_plus_ending(self):
        parses = self.reader.analyze("qokedy")
        self.assertEqual(
            [(p.roots, p.ending) for p in parses],
            [(("qok",), "edy")],
        )

    def test_compound_root_sequence(self):
        parses = self.reader.analyze("qokchdy")
        self.assertIn((("qok", "ch"), "dy"), [
            (p.roots, p.ending) for p in parses
        ])

    def test_ambiguity_is_preserved(self):
        parses = self.reader.analyze("qokchy")
        segmentations = {p.segmentation for p in parses}
        self.assertIn("qok-chy", segmentations)
        self.assertIn("qok+ch-y", segmentations)
        self.assertGreaterEqual(len(parses), 2)

    def test_measure_and_unknown_tokens_are_not_guessed(self):
        self.assertEqual(self.reader.analyze("daiin"), [])
        self.assertEqual(self.reader.analyze("qokxyz"), [])
        self.assertEqual(self.reader.analyze(""), [])

    def test_read_keeps_unresolved_tokens(self):
        rows = self.reader.read(["qokedy", "daiin"])
        self.assertEqual([row["status"] for row in rows],
                         ["parsed", "unresolved"])
        self.assertEqual(rows[1]["analyses"], [])

    def test_evaluate_reports_coverage_and_ambiguity(self):
        report = self.reader.evaluate([["qokedy", "qokchy", "daiin"]])
        self.assertEqual(report["tokens"], 3)
        self.assertEqual(report["parsed_tokens"], 2)
        self.assertEqual(report["unresolved_tokens"], 1)
        self.assertGreaterEqual(report["ambiguous_tokens"], 1)


if __name__ == "__main__":
    unittest.main()
