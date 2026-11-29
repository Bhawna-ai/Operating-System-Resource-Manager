import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault("OSRM_LOG_DIR", tempfile.mkdtemp())

from osrm import analysis, bashbridge, validators as V     # noqa: E402
import main as app                                           # noqa: E402


class IntegrationTests(unittest.TestCase):
    def test_full_analysis_writes_outputs(self):
        with tempfile.TemporaryDirectory() as d:
            data = app.load_data(ROOT / "data" / "sample_input.json")
            text, files = analysis.full_analysis(data, d)
            for name in ("analysis_report.txt", "scheduling_metrics.csv", "disk_scheduling.csv"):
                self.assertIn(name, files)
            self.assertIn("Deadlocked processes", text)

    def test_load_data_errors(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "bad.json"; bad.write_text("{not json")
            partial = Path(d) / "partial.json"; partial.write_text(json.dumps({"disk": {}}))
            for p in (bad, partial, Path(d) / "missing.json"):
                with self.subTest(p=p.name), self.assertRaises(V.ValidationError):
                    app.load_data(p)

    @unittest.skipIf(bashbridge.shutil.which("bash") is None, "bash not installed")
    def test_bash_scripts(self):
        self.assertIn("Kernel", bashbridge.run_script("sysinfo.sh"))
        self.assertIn("No log entries", bashbridge.run_script("log_summary.sh", "/nonexistent.log"))
        with self.assertRaises(bashbridge.BashIntegrationError):
            bashbridge.run_script("does_not_exist.sh")

    def test_logging_creates_file(self):
        from osrm.logger import log_path
        analysis.log.info("test entry")
        self.assertTrue(log_path().exists())

    def test_cli_missing_input_returns_error_code(self):
        r = subprocess.run([sys.executable, str(ROOT / "main.py"), "--input", "nope.json", "--batch"],
                           capture_output=True, text=True, env={**os.environ, "OSRM_LOG_DIR": tempfile.mkdtemp()})
        self.assertEqual(r.returncode, 2)
        self.assertIn("not found", r.stderr)

    def test_menu_survives_bad_input(self):
        feed = "1\nabc\n0\n-5\n3\n42\n2\n0\n99\nx\n0\n"        # bad quantum x3, bad option, exit
        r = subprocess.run([sys.executable, str(ROOT / "main.py")], input=feed, capture_output=True, text=True,
                           env={**os.environ, "OSRM_LOG_DIR": tempfile.mkdtemp()})
        self.assertEqual(r.returncode, 0)
        self.assertIn("Invalid input", r.stdout)
        self.assertIn("Unknown option", r.stdout)
        self.assertIn("Goodbye", r.stdout)

    def test_menu_handles_eof(self):
        r = subprocess.run([sys.executable, str(ROOT / "main.py")], input="", capture_output=True, text=True,
                           env={**os.environ, "OSRM_LOG_DIR": tempfile.mkdtemp()})
        self.assertEqual(r.returncode, 0)


if __name__ == "__main__":
    unittest.main()
