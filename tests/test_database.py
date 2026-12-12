import tempfile
import unittest
from pathlib import Path

from kotoflow import database as db


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.old_path = db.DB_PATH
        self.tmp = tempfile.TemporaryDirectory()
        db.DB_PATH = Path(self.tmp.name) / "test.db"
        db.init_db()
        self.project = db.create_project("Test chapter")

    def tearDown(self):
        db.DB_PATH = self.old_path
        self.tmp.cleanup()

    def test_create_and_update_dialogue(self):
        db.add_line(self.project, "こんにちは")
        line = db.list_lines(self.project)[0]
        self.assertEqual(line["japanese"], "こんにちは")
        db.update_line(line["id"], "Hello!", "Checked", "reviewed")
        updated = db.list_lines(self.project)[0]
        self.assertEqual(updated["english"], "Hello!")
        self.assertEqual(updated["status"], "reviewed")

    def test_quality_flags_missing_translation(self):
        db.add_line(self.project, "ありがとう")
        self.assertTrue(
            any("empty" in issue for issue in db.run_quality_checks(self.project))
        )

    def test_glossary_check(self):
        db.add_line(self.project, "先生が来た")
        db.add_glossary(self.project, "先生", "teacher")
        issues = db.run_quality_checks(self.project)
        self.assertTrue(any("glossary" in issue for issue in issues))


if __name__ == "__main__":
    unittest.main()
