import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from devforge.doctor import _default_run, run_doctor  # noqa: E402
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

            # Non-directory regular file must return [] cleanly instead of NotADirectoryError
            file_target = root / "file.txt"
            file_target.write_text("hi", encoding="utf-8")
            self.assertEqual(collect_git_summaries(file_target), [])

    def test_doctor_handles_missing_home_and_non_cp1252_git_commit(self):
        with patch("devforge.doctor.Path.home", side_effect=RuntimeError("no home")):
            rc, out = _default_run(["definitely-nonexistent-binary-xyz-123"])
            self.assertEqual(rc, 1)
            self.assertEqual(out, "")
            report = run_doctor(which_fn=lambda _n: None, run_fn=lambda _a: (1, ""))
            self.assertEqual(report["ssh_public_keys"], [])

        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "utf8-repo"
            repo.mkdir()
            subprocess.run(["git", "init", "-b", "main"], cwd=repo, check=True, capture_output=True)
            subprocess.run(["git", "config", "user.name", "Tester"], cwd=repo, check=True, capture_output=True)
            subprocess.run(["git", "config", "user.email", "t@example.com"], cwd=repo, check=True, capture_output=True)
            (repo / "a.txt").write_text("hi", encoding="utf-8")
            subprocess.run(["git", "add", "a.txt"], cwd=repo, check=True, capture_output=True)
            # U+706B has byte 0x81 in UTF-8 which fails cp1252 without explicit encoding="utf-8"
            subprocess.run(["git", "commit", "-m", "utf8 \u706b fix"], cwd=repo, check=True, capture_output=True)

            summaries = collect_git_summaries(repo)
            self.assertEqual(len(summaries), 1)
            self.assertIn("utf8", summaries[0]["last_commit"])


if __name__ == "__main__":
    unittest.main()
