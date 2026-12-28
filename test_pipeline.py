import sqlite3
import unittest

from pipeline import load, report, transform

AIR = {"time": ["2026-01-01T00:00", "2026-01-01T01:00", "2026-01-01T02:00"], "pm2_5": [10, -5, 99]}
WEATHER = {"time": AIR["time"], "precipitation": [0, 1, 2]}


class PipelineTest(unittest.TestCase):
    def test_transform(self):
        rows = transform("Bangkok", AIR, WEATHER, "2026-01-01T01:00")
        self.assertEqual(len(rows), 2)
        self.assertIsNone(rows[1][2])

    def test_load_twice_has_no_duplicates(self):
        db = sqlite3.connect(":memory:")
        rows = transform("Bangkok", AIR, WEATHER, "2026-01-02")
        load(db, rows)
        load(db, rows)
        self.assertEqual(db.execute("SELECT COUNT(*) FROM hourly").fetchone()[0], 3)
        self.assertIn("Bangkok", report(db))


if __name__ == "__main__":
    unittest.main()
