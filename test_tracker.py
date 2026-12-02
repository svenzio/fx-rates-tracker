"""Tests unitaires pour fx-rates-tracker."""

import tempfile
import unittest
from pathlib import Path

from tracker import check_alerts, export_csv, get_demo_data, init_db, save_rates


class TestFxRatesTracker(unittest.TestCase):
    def test_save_rates_is_idempotent(self) -> None:
        """Exécuter deux fois la sauvegarde sur la même date ne crée pas de doublons."""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            conn = init_db(db_path)
            try:
                payload = get_demo_data()
                save_rates(conn, payload)
                save_rates(conn, payload)
                count = conn.execute("SELECT COUNT(*) FROM exchange_rates").fetchone()[0]
                self.assertEqual(count, len(payload["rates"]))
            finally:
                conn.close()

    def test_export_csv_writes_header_and_rows(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            csv_path = Path(tmpdir) / "out.csv"
            conn = init_db(db_path)
            try:
                payload = get_demo_data()
                save_rates(conn, payload)
                exported = export_csv(conn, csv_path)
                self.assertEqual(exported, len(payload["rates"]))
                lines = csv_path.read_text(encoding="utf-8").strip().splitlines()
                self.assertEqual(lines[0], "date;base;devise;taux")
                self.assertEqual(len(lines), len(payload["rates"]) + 1)
            finally:
                conn.close()

    def test_check_alerts_triggers_above_threshold(self) -> None:
        alerts = check_alerts({"USD": 1.10, "GBP": 0.80}, {"USD": 1.08, "GBP": 0.85})
        self.assertEqual(len(alerts), 1)
        self.assertIn("USD", alerts[0])


if __name__ == "__main__":
    unittest.main()
