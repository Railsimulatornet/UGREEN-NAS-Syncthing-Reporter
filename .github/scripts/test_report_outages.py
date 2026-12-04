import importlib.util
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch

SRC = Path(__file__).parents[2] / "syncthing/syncthing_reporter_py/report.py"
spec = importlib.util.spec_from_file_location('syncthing_report_fixture', SRC)
report = importlib.util.module_from_spec(spec)
with TemporaryDirectory() as state, patch.dict('os.environ', {'STATE_DIR': state}):
    spec.loader.exec_module(report)


class ReportOutageTests(unittest.TestCase):
    def test_api_unreachable_and_unreadable_file_are_both_reported(self):
        folders = [{"id": "fixture", "display": "Fixture"}]

        def get(endpoint, **kwargs):
            if endpoint == "/rest/db/status":
                raise report.requests.ConnectionError("Fixture API unavailable")
            return {"errors": [{"path": "fixture/busy.txt", "error": "permission denied"}]}

        with patch.object(report, "st_get", side_effect=get):
            rows, api_errors = report.collect_status(folders)
            file_errors, file_api_errors = report.collect_folder_errors(folders)
        self.assertEqual(rows, [])
        self.assertEqual(file_api_errors, [])
        self.assertIn("Fixture API unavailable", api_errors[0]["error"])
        self.assertEqual(file_errors["fixture"]["errors"][0]["path"], "fixture/busy.txt")
        rendered = report.render_html("fixture-nas", rows, api_errors, file_errors, {}, 24)
        self.assertIn("Fixture API unavailable", rendered)
        self.assertIn("fixture/busy.txt", rendered)
        self.assertIn("permission denied", rendered)


if __name__ == "__main__":
    unittest.main()
