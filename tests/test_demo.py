import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from rai_bench.demo import run_demo


class DemoTests(unittest.TestCase):
    def test_run_demo_writes_reproducible_artifacts(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)

            outputs = run_demo(root)

            self.assertTrue(outputs.raw_jsonl.exists())
            self.assertTrue(outputs.sqlite_db.exists())
            self.assertTrue(outputs.markdown_report.exists())
            self.assertTrue(outputs.csv_report.exists())
            self.assertIn("RyzenAI OGA 性能对比报告", outputs.markdown_report.read_text(encoding="utf-8"))

            connection = sqlite3.connect(outputs.sqlite_db)
            try:
                count = connection.execute("select count(*) from run_attempts").fetchone()[0]
            finally:
                connection.close()

            self.assertEqual(count, 4)


if __name__ == "__main__":
    unittest.main()
