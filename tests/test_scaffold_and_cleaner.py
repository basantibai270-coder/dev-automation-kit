import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from devforge.cleaner import clean_artifacts, scan_artifacts  # noqa: E402
from devforge.scaffold import scaffold_project, validate_project_name  # noqa: E402


class ScaffoldAndCleanerTests(unittest.TestCase):
    def test_validate_project_name_rejects_traversal_and_unsafe_chars(self):
        self.assertEqual(validate_project_name("my-app_01"), "my-app_01")
        for bad in ("", "   ", ".", "..", "../escape", "a/b", "a\\b", "bad name!"):
            with self.assertRaises(ValueError):
                validate_project_name(bad)

    def test_scaffold_project_creates_files_and_prevents_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            result = scaffold_project("demo-api", destination=base, template="python")
            project_dir = Path(result["path"])
            self.assertTrue((project_dir / "README.md").is_file())
            self.assertTrue((project_dir / ".gitignore").is_file())
            self.assertTrue((project_dir / "src" / "app.py").is_file())
            self.assertTrue((project_dir / "tests" / "test_app.py").is_file())

            with self.assertRaises(FileExistsError):
                scaffold_project("demo-api", destination=base, template="python")

            # force=True overwrites cleanly; web template scaffolds static starter
            forced = scaffold_project("demo-api", destination=base, template="python", force=True)
            self.assertEqual(forced["name"], "demo-api")
            web = scaffold_project("demo-web", destination=base, template="web")
            self.assertTrue((Path(web["path"]) / "index.html").is_file())

            with self.assertRaises(ValueError):
                scaffold_project("demo-api", destination=base, template="rust")

    def test_clean_artifacts_defaults_to_dry_run_refuses_roots_and_deletes_only_with_apply(self):
        for unsafe in ("", "   ", "/", str(Path.home())):
            with self.assertRaises(ValueError):
                clean_artifacts(unsafe, apply=True)
        if os.name == "nt":
            for win_unsafe in ("C:\\", "C:\\Windows", "C:\\Users"):
                if Path(win_unsafe).exists():
                    with self.assertRaises(ValueError):
                        clean_artifacts(win_unsafe, apply=True)

        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp) / "workspace"
            proj = workspace / "sample-proj"
            cache_dir = proj / "__pycache__"
            src_dir = proj / "src"
            real_data = workspace / "real-data"
            cache_dir.mkdir(parents=True)
            src_dir.mkdir(parents=True)
            real_data.mkdir(parents=True)
            (cache_dir / "mod.pyc").write_bytes(b"12345")
            (src_dir / "keep.py").write_text("print('ok')\n", encoding="utf-8")
            (real_data / "important.txt").write_text("keep-me", encoding="utf-8")

            # Junction/symlinked artifact dir must NEVER be traversed or deleted
            link_path = proj / "node_modules"
            if os.name == "nt":
                subprocess.run(
                    ["cmd", "/c", "mklink", "/J", str(link_path), str(real_data)],
                    check=True,
                    capture_output=True,
                )
            else:
                link_path.symlink_to(real_data, target_is_directory=True)

            dry = clean_artifacts(workspace, apply=False)
            self.assertEqual(dry["applied"], False)
            self.assertEqual(len(dry["targets"]), 1)
            self.assertEqual(dry["total_bytes"], 5)
            self.assertTrue(cache_dir.exists())

            applied = clean_artifacts(workspace, apply=True)
            self.assertEqual(applied["applied"], True)
            self.assertEqual(applied["deleted_count"], 1)
            self.assertFalse(cache_dir.exists())
            self.assertTrue((real_data / "important.txt").exists())
            self.assertTrue((src_dir / "keep.py").exists())


if __name__ == "__main__":
    unittest.main()
