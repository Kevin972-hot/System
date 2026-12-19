import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from check_article import check


TITLE = "Буква" * 13


class CheckArticleTest(unittest.TestCase):
    def test_checks_only_body_length_and_includes_boundaries(self):
        for length in (5500, 7500):
            with self.subTest(length=length):
                self.assertEqual(check(f"{TITLE}\n\n" + "я" * length, "guide")[0], [])
        for length in (5499, 7501):
            with self.subTest(length=length):
                self.assertTrue(any("Тело:" in issue for issue in check(
                    f"{TITLE}\n\n" + "я" * length, "guide"
                )[0]))

    def test_case_uses_core_quote_range_guide_can_have_no_quotes(self):
        text = f"{TITLE}\n\n«" + ("а" * 1500) + "»" + ("б" * 4498)
        errors, warnings, share = check(text, "case")
        self.assertEqual(share, 25)
        self.assertEqual(errors, [])
        self.assertFalse(any("кавычках" in warning for warning in warnings))
        text = f"{TITLE}\n\n" + "я" * 6000
        self.assertTrue(any("кавычках" in warning for warning in check(text, "case")[1]))
        self.assertFalse(any("кавычках" in warning for warning in check(text, "guide")[1]))

    def test_flags_publishable_format_errors(self):
        body = "Дубль абзаца.\n\nДУБЛЬ абзаца.\n\n**Текст** — ««цитата»»\n\nТеги: [ИСТОЧНИК]"
        errors, _, _ = check(f"{TITLE}\n\n{body}", "guide")
        for fragment in ("разметку", "длинное тире", "кавычки", "повторяются", "служебные"):
            with self.subTest(fragment=fragment):
                if fragment == "разметку":
                    fragment = "Markdown"
                self.assertTrue(any(fragment in error for error in errors), errors)

    def test_cli_exit_codes_and_human_review_reminder(self):
        script = Path(__file__).with_name("check_article.py")
        with tempfile.TemporaryDirectory() as directory:
            draft = Path(directory) / "article.txt"
            cmd = [sys.executable, str(script), str(draft), "--mode", "guide"]
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 2)
            draft.write_text("Короткий заголовок\n\nКороткий текст.", encoding="utf-8")
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 1)
            draft.write_text(f"{TITLE}\n\n" + "я" * 6000, encoding="utf-8-sig")
            result = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0)
            self.assertIn("Проверьте факты", result.stdout)
