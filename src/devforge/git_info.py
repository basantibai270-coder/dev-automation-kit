"""Read-only Git repository summary collector."""

from __future__ import annotations

import subprocess
from pathlib import Path


def _git_output(repo: Path, args: list[str]) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=repo,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
        )
        return proc.returncode, (proc.stdout or "").strip()
    except (OSError, subprocess.SubprocessError):
        return 1, ""


def _summarize_repo(repo: Path) -> dict:
    rc_branch, branch = _git_output(repo, ["rev-parse", "--abbrev-ref", "HEAD"])
    if rc_branch != 0 or not branch:
        rc_sym, sym = _git_output(repo, ["symbolic-ref", "--short", "HEAD"])
        branch = sym if rc_sym == 0 and sym else "HEAD"

    rc_status, status_out = _git_output(repo, ["status", "--porcelain"])
    dirty_count = len([ln for ln in status_out.splitlines() if ln.strip()]) if rc_status == 0 else 0

    rc_log, last_commit = _git_output(repo, ["log", "-1", "--oneline"])
    if rc_log != 0 or not last_commit:
        last_commit = "(no commits yet)"

    return {
        "name": repo.name,
        "path": str(repo),
        "branch": branch,
        "dirty_count": dirty_count,
        "last_commit": last_commit,
    }


def collect_git_summaries(root_path: Path | str) -> list[dict]:
    """Collect read-only summaries for a git repo or subdirectories inside a workspace."""
    root = Path(root_path).resolve()
    if not root.exists() or not root.is_dir():
        return []

    if (root / ".git").exists():
        return [_summarize_repo(root)]

    repos = sorted(
        (p for p in root.iterdir() if p.is_dir() and (p / ".git").exists()),
        key=lambda p: p.name.lower(),
    )
    return [_summarize_repo(repo) for repo in repos]
