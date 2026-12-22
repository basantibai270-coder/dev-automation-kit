import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from devforge.cli import main  # noqa: E402
from devforge.report import build_html_report  # noqa: E402


class ReportAndCliTests(unittest.TestCase):
    def test_build_html_report_escapes_script_injection_safely(self):
        doctor_data = {
            "tools": [{"name": "git", "installed": True, "path": "/usr/bin/git"}],
            "git_config": {"user_name": "<script>alert(1)</script>", "user_email": "ok@example.com"},
            "ssh_public_keys": ["id_<img src=x>.pub"],
            "warnings": ["Check <script>warn</script>"],
        }
        git_data = [
            {
                "name": "<script>bad-repo</script>",
                "path": "/tmp/bad",
                "branch": "main",
                "dirty_count": 2,
                "last_commit": "abc123 <img onerror=alert(1)>",
            }
        ]
        clean_data = {"root": "/tmp/ws", "targets": [], "total_bytes": 0}

        html_out = build_html_report(doctor_data, git_data, clean_data)
        self.assertNotIn("<script>alert(1)</script>", html_out)
        self.assertNotIn("<script>bad-repo</script>", html_out)
        self.assertNotIn("<img onerror=alert(1)>", html_out)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html_out)
        self.assertIn("&lt;script&gt;bad-repo&lt;/script&gt;", html_out)

    def test_cli_subcommands_doctor_scaffold_clean_and_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "ws"
            ws.mkdir()

            # 1. doctor --json
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = main(["doctor", "--json"])
            self.assertEqual(rc, 0)
            parsed = json.loads(buf.getvalue())
            self.assertIn("tools", parsed)

            # 2. scaffold node project
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = main(["scaffold", "sample-node", "--template", "node", "--dest", str(ws)])
            self.assertEqual(rc, 0)
            self.assertTrue((ws / "sample-node" / "package.json").is_file())

            # 3. clean-scan dry-run
            cache = ws / "sample-node" / "__pycache__"
            cache.mkdir()
            (cache / "a.pyc").write_bytes(b"123")
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = main(["clean-scan", str(ws), "--json"])
            self.assertEqual(rc, 0)
            self.assertEqual(json.loads(buf.getvalue())["deleted_count"], 0)
            self.assertTrue(cache.exists())

            # 4. report generation
            report_file = ws / "station-report.html"
            rc = main(["report", str(ws), "--out", str(report_file)])
            self.assertEqual(rc, 0)
            self.assertTrue(report_file.is_file())
            self.assertIn("DevForge Workstation Report", report_file.read_text(encoding="utf-8"))

            # 5. invalid scaffold name returns non-zero cleanly
            rc_bad = main(["scaffold", "../bad", "--dest", str(ws)])
            self.assertNotEqual(rc_bad, 0)


if __name__ == "__main__":
    unittest.main()
