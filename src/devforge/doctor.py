"""Developer toolchain, Git config, and SSH public-key health checks."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Callable

DEFAULT_TOOLS = ("git", "node", "npm", "python", "gh", "code")


def _default_run(args: list[str]) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            args,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
        )
        return proc.returncode, proc.stdout or ""
    except (OSError, subprocess.SubprocessError):
        return 1, ""


def run_doctor(
    which_fn: Callable[[str], str | None] | None = None,
    run_fn: Callable[[list[str]], tuple[int, str]] | None = None,
    ssh_dir: Path | None = None,
) -> dict:
    """Inspect installed dev tools, global Git author config, and *.pub SSH keys."""
    probe_which = which_fn or shutil.which
    probe_run = run_fn or _default_run

    target_ssh: Path | None
    if ssh_dir is not None:
        target_ssh = Path(ssh_dir)
    else:
        try:
            target_ssh = Path.home() / ".ssh"
        except RuntimeError:
            target_ssh = None

    tools = []
    for name in DEFAULT_TOOLS:
        path = probe_which(name)
        tools.append({"name": name, "installed": bool(path), "path": path})

    rc_name, out_name = probe_run(["git", "config", "--global", "--get", "user.name"])
    rc_email, out_email = probe_run(["git", "config", "--global", "--get", "user.email"])
    user_name = out_name.strip() if rc_name == 0 and out_name.strip() else None
    user_email = out_email.strip() if rc_email == 0 and out_email.strip() else None

    pub_keys: list[str] = []
    if target_ssh is not None and target_ssh.is_dir():
        try:
            pub_keys = sorted(
                p.name for p in target_ssh.iterdir() if p.is_file() and p.name.endswith(".pub")
            )
        except OSError:
            pub_keys = []

    warnings: list[str] = []
    if not any(t["name"] == "git" and t["installed"] for t in tools):
        warnings.append("Git is not installed or missing from PATH.")
    if not user_name:
        warnings.append("Global Git user.name is not set.")
    if not user_email:
        warnings.append("Global Git user.email is not set.")
    if not pub_keys:
        warnings.append("No public SSH key (*.pub) found in ~/.ssh.")

    return {
        "tools": tools,
        "git_config": {"user_name": user_name, "user_email": user_email},
        "ssh_public_keys": pub_keys,
        "warnings": warnings,
    }
