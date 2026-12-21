import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from devforge.doctor import run_doctor  # noqa: E402
from devforge.git_info import collect_git_summaries  # noqa: E402


class DoctorAndGitTests(unittest.TestCase):
    def test_run_doctor_handles_missing_tools_and_only_lists_pub_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            ssh_dir = Path(tmp) / ".ssh"
            ssh_dir.mkdir()
            (ssh_dir / "id_ed25519").write_text("PRIVATE-SECRET-DO-NOT-READ", encoding="utf-8")
            (ssh_dir / "id_ed25519.pub").write_text("ssh-ed25519 AAAA", encoding="utf-8")

            report = run_doctor(
                which_fn=lambda name: f"/usr/bin/{name}" if name in ("git", "python") else None,
                run_fn=lambda args: (1, "") if "user.email" in args else (0, "Tester\n"),
                ssh_dir=ssh_dir,
            )

            tools = {item["name"]: item for item in report["tools"]}
            self.assertEqual(tools["git"]["installed"], True)
            self.assertEqual(tools["node"]["installed"], False)
            self.assertEqual(report["git_config"]["user_name"], "Tester")
            self.assertEqual(report["git_config"]["user_email"], None)
            self.assertEqual(report["ssh_public_keys"], ["id_ed25519.pub"])
            self.assertIn("warnings", report)
            self.assertTrue(any("user.email" in w for w in report["warnings"]))

    def test_collect_git_summaries_handles_unborn_repo_dirty_repo_and_non_git_dirs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Non-git folder
            (root / "plain-folder").mkdir()

            # Unborn git repo (no commits yet)
            unborn = root / "unborn-repo"
            unborn.mkdir()
            subprocess.run(["git", "init", "-b", "main"], cwd=unborn, check=True, capture_output=True)

            # Committed + dirty git repo
            active = root / "active-repo"
            active.mkdir()
            subprocess.run(["git", "init", "-b", "main"], cwd=active, check=True, capture_output=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=active, check=True, capture_output=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=active, check=True, capture_output=True)
            (active / "README.md").write_text("# Active\n", encoding="utf-8")
            subprocess.run(["git", "add", "README.md"], cwd=active, check=True, capture_output=True)
            subprocess.run(["git", "commit", "-m", "init"], cwd=active, check=True, capture_output=True)
            (active / "dirty.txt").write_text("untracked", encoding="utf-8")

            summaries = collect_git_summaries(root)
            by_name = {s["name"]: s for s in summaries}

            self.assertNotIn("plain-folder", by_name)
            self.assertEqual(by_name["unborn-repo"]["branch"], "main")
            self.assertEqual(by_name["unborn-repo"]["last_commit"], "(no commits yet)")
            self.assertEqual(by_name["active-repo"]["branch"], "main")
            self.assertEqual(by_name["active-repo"]["dirty_count"], 1)
            self.assertIn("init", by_name["active-repo"]["last_commit"])


if __name__ == "__main__":
    unittest.main()
