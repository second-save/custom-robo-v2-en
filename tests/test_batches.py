"""Tests for the batch tool's auto-wrapper and shared-translation grouping."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import batches
import crv2_text
import fit


@unittest.skipUnless((ROOT / "rom" / "crv2.z64").is_file(), "needs rom/crv2.z64")
class TestWrap(unittest.TestCase):
    def wrap(self, en, richtext=False, px=196, lines=3):
        return batches.wrap_text(en, richtext=richtext, max_px=px, max_lines=lines, metrics=crv2_text.get_tuned_metrics())

    def test_fitting_text_is_untouched(self):
        en = '$F00Mom: "Here you go."$W$P"Have a lot of fun, dear,$Rout there!"$W'
        self.assertEqual(self.wrap(en), en)

    def test_overflow_is_paged_without_losing_words(self):
        en = ('$F00Genta$R"' + "This is a really long speech about Robos. " * 8).rstrip() + '"$W'
        out = self.wrap(en)
        self.assertEqual(fit.check_fit(out, "story_dialogue_portrait"), [])
        self.assertTrue(out.startswith('$F00Genta$R"This'))
        self.assertTrue(out.endswith('"$W'))
        words = lambda s: s.replace("$W", "").replace("$P", " ").replace("$R", " ").replace('"', "").split()
        self.assertEqual(words(out), words(en))

    def test_stub_lines_and_quote_before_portrait_are_repaired(self):
        out = self.wrap('$F00Mom: "Hi."$W$P"$F05I wonder how$Rhe\'s$Rdoing out there today."$W')
        self.assertIn('$P$F05"I wonder', out)
        self.assertNotIn("$Rhe's$R", out)

    def test_richtext_keeps_items_apart(self):
        out = self.wrap("Type: A{br}" + "word " * 30, richtext=True, px=120, lines=9)
        self.assertTrue(out.startswith("Type: A{br}word"))

    def test_identical_story_lines_share_a_group(self):
        a = {"id": "a", "store": "story", "chapter": 3, "box": "x", "jp": "はい", "sync_group": ""}
        self.assertEqual(batches.group_of(a), batches.group_of({**a, "id": "b", "chapter": 9}))
        self.assertEqual(batches.group_of({**a, "chapter": 1}), "a")


if __name__ == "__main__":
    unittest.main()
