import io
import json
import os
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
                "branch": "feat/<script>br</script>",
                "dirty_count": 2,
                "last_commit": "abc123 <img onerror=alert(1)>",
            }
        ]
        clean_data = {"root": "/tmp/<script>ws</script>", "targets": [], "total_bytes": 0}

        html_out = build_html_report(doctor_data, git_data, clean_data)
        for dangerous in (
            "<script>alert(1)</script>",
            "<script>bad-repo</script>",
            "<script>br</script>",
            "<script>ws</script>",
            "<img onerror=alert(1)>",
            "<img src=x>",
        ):
            self.assertNotIn(dangerous, html_out)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html_out)
        self.assertIn("&lt;script&gt;ws&lt;/script&gt;", html_out)
        self.assertIn("id_&lt;img src=x&gt;.pub", html_out)

    def test_cli_subcommands_doctor_scaffold_clean_git_and_report(self):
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

            # 3. git-summary --json
            subprocess.run(["git", "init", "-b", "main"], cwd=ws / "sample-node", check=True, capture_output=True)
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = main(["git-summary", str(ws), "--json"])
            self.assertEqual(rc, 0)
            git_out = json.loads(buf.getvalue())
            self.assertEqual(git_out[0]["name"], "sample-node")

            # 4. clean-scan dry-run
            cache = ws / "sample-node" / "__pycache__"
            cache.mkdir()
            (cache / "a.pyc").write_bytes(b"123")
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = main(["clean-scan", str(ws), "--json"])
            self.assertEqual(rc, 0)
            self.assertEqual(json.loads(buf.getvalue())["deleted_count"], 0)
            self.assertTrue(cache.exists())

            # 5. report generation
            report_file = ws / "station-report.html"
            rc = main(["report", str(ws), "--out", str(report_file)])
            self.assertEqual(rc, 0)
            self.assertTrue(report_file.is_file())
            self.assertIn("DevForge Workstation Report", report_file.read_text(encoding="utf-8"))

            # 6. invalid scaffold names return non-zero cleanly
            for bad in ("../bad", ".", ""):
                self.assertNotEqual(main(["scaffold", bad, "--dest", str(ws)]), 0)

    def test_module_execution_from_repo_root_is_not_shadowed(self):
        repo_root = Path(__file__).resolve().parents[1]
        env = dict(os.environ, PYTHONPATH=str(repo_root / "src"))
        proc = subprocess.run(
            [sys.executable, "-B", "-m", "devforge.cli", "--help"],
            cwd=repo_root,
            env=env,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)


if __name__ == "__main__":
    unittest.main()
