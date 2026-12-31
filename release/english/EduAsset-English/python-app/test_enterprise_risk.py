import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import enterprise


class EnterpriseRiskTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "eduasset-test.sqlite"
        source = Path(__file__).parent.parent / "data" / "eduasset.sqlite"
        shutil.copy2(source, self.db)
        self.previous_db = enterprise.DB
        enterprise.DB = self.db

    def tearDown(self):
        enterprise.DB = self.previous_db
        self.tmp.cleanup()

    def test_failure_signals_create_explainable_risk_alert(self):
        c = enterprise.db()
        asset_id = c.execute("SELECT id FROM assets ORDER BY id LIMIT 1").fetchone()[0]
        c.executemany(
            "INSERT INTO asset_failure_signals(asset_id,signal_type,severity,source,details) VALUES(?,?,?,?,?)",
            [(asset_id, "test", 5, "automated-test", "synthetic test signal") for _ in range(6)],
        )
        c.execute("INSERT INTO inspections(asset_id,inspected_by,inspection_date,overall_result,notes) VALUES(?,?,?,?,?)", (asset_id, "test", "2026-12-30", "مردود", "synthetic failed inspection"))
        c.commit()
        c.close()

        alerts = enterprise.calculate_risks()
        matching = [x for x in alerts if x["asset_id"] == asset_id]
        self.assertTrue(matching)
        self.assertGreaterEqual(matching[0]["score"], 30)
        self.assertIn("سیگنال خرابی", matching[0]["reason"])

        c = enterprise.db()
        stored = c.execute(
            "SELECT risk_score,risk_level,reason FROM predictive_alerts WHERE asset_id=? ORDER BY id DESC LIMIT 1",
            (asset_id,),
        ).fetchone()
        c.close()
        self.assertIsNotNone(stored)
        self.assertGreaterEqual(stored["risk_score"], 30)

    def test_risk_calculation_returns_empty_when_no_asset_meets_threshold(self):
        alerts = enterprise.calculate_risks()
        self.assertEqual(alerts, [])


if __name__ == "__main__":
    unittest.main()
