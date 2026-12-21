"""Safe workspace artifact scanner and opt-in cleaner."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

ARTIFACT_DIR_NAMES = frozenset({"__pycache__", ".pytest_cache", "node_modules", "dist", "build", ".next"})


def _validate_scan_root(root_path: Path | str) -> Path:
    root = Path(root_path).resolve()
    if not root.exists() or not root.is_dir():
        raise ValueError(f"Scan path does not exist or is not a directory: '{root}'")
    if root == root.parent:
        raise ValueError("Refusing to scan filesystem root directory.")
    try:
        if root == Path.home().resolve():
            raise ValueError("Refusing to scan user home directory directly; pass a project/workspace subfolder.")
    except RuntimeError:
        pass
    return root


def _dir_size_bytes(directory: Path) -> int:
    total = 0
    for dirpath, _dirnames, filenames in os.walk(directory, followlinks=False):
        for fname in filenames:
            fpath = Path(dirpath) / fname
            if not fpath.is_symlink():
                try:
                    total += fpath.stat().st_size
                except OSError:
                    pass
    return total


def scan_artifacts(root_path: Path | str) -> dict:
    """Scan a workspace directory for removable build/cache directories without deleting."""
    root = _validate_scan_root(root_path)
    targets: list[dict] = []

    for dirpath, dirnames, _filenames in os.walk(root, followlinks=False):
        current = Path(dirpath)
        matched = [d for d in dirnames if d in ARTIFACT_DIR_NAMES and not (current / d).is_symlink()]
        # Prune matched artifact directories and hidden .git directories from further descent.
        dirnames[:] = sorted(
            d for d in dirnames if d not in ARTIFACT_DIR_NAMES and d != ".git" and not (current / d).is_symlink()
        )
        for name in sorted(matched):
            candidate = (current / name).resolve()
            if candidate.is_relative_to(root):
                targets.append({"path": str(candidate), "name": name, "size_bytes": _dir_size_bytes(candidate)})

    total_bytes = sum(t["size_bytes"] for t in targets)
    return {"root": str(root), "targets": targets, "total_bytes": total_bytes}


def clean_artifacts(root_path: Path | str, apply: bool = False) -> dict:
    """Scan workspace artifacts and delete them only when apply=True."""
    scan = scan_artifacts(root_path)
    root = Path(scan["root"])
    deleted_count = 0

    if apply:
        for item in scan["targets"]:
            target = Path(item["path"]).resolve()
            if target.is_relative_to(root) and target != root and target.exists() and not target.is_symlink():
                shutil.rmtree(target)
                deleted_count += 1

    return {
        "root": scan["root"],
        "applied": bool(apply),
        "targets": scan["targets"],
        "total_bytes": scan["total_bytes"],
        "deleted_count": deleted_count,
    }
