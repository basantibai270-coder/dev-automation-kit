"""Safe workspace artifact scanner and opt-in cleaner."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

ARTIFACT_DIR_NAMES = frozenset({"__pycache__", ".pytest_cache", "node_modules", "dist", "build", ".next"})


def _is_link_or_junction(path: Path) -> bool:
    return path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction())


def _forbidden_paths() -> set[str]:
    candidates = [
        "/bin",
        "/boot",
        "/dev",
        "/etc",
        "/lib",
        "/lib64",
        "/proc",
        "/root",
        "/run",
        "/sbin",
        "/sys",
        "/usr",
        "/var",
        "/System",
        "/Library",
        "/Applications",
        "/Users",
    ]
    if os.name == "nt":
        sys_root = os.environ.get("SystemRoot", r"C:\Windows")
        prog_files = os.environ.get("ProgramFiles", r"C:\Program Files")
        prog_x86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
        prog_data = os.environ.get("ProgramData", r"C:\ProgramData")
        candidates.extend([sys_root, prog_files, prog_x86, prog_data, r"C:\Users"])

    normalized: set[str] = set()
    for item in candidates:
        try:
            resolved = str(Path(item).resolve())
            normalized.add(resolved.lower() if os.name == "nt" else resolved)
        except OSError:
            pass
    return normalized


def _validate_scan_root(root_path: Path | str) -> Path:
    if root_path is None or (isinstance(root_path, str) and not root_path.strip()):
        raise ValueError("Scan path must be a non-empty directory path.")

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

    norm_root = str(root).lower() if os.name == "nt" else str(root)
    if norm_root in _forbidden_paths():
        raise ValueError(f"Refusing to scan protected system/user directory: '{root}'")
    return root


def _dir_size_bytes(directory: Path) -> int:
    if _is_link_or_junction(directory):
        return 0
    total = 0
    for dirpath, dirnames, filenames in os.walk(directory, followlinks=False):
        current = Path(dirpath)
        dirnames[:] = [d for d in dirnames if not _is_link_or_junction(current / d)]
        for fname in filenames:
            fpath = current / fname
            if not _is_link_or_junction(fpath):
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
        matched = [
            d for d in dirnames if d in ARTIFACT_DIR_NAMES and not _is_link_or_junction(current / d)
        ]
        # Prune matched artifact directories, symlinks/junctions, and .git directories.
        dirnames[:] = sorted(
            d
            for d in dirnames
            if d not in ARTIFACT_DIR_NAMES and d != ".git" and not _is_link_or_junction(current / d)
        )
        for name in sorted(matched):
            raw_candidate = current / name
            if _is_link_or_junction(raw_candidate):
                continue
            resolved = raw_candidate.resolve()
            if resolved.is_relative_to(root):
                targets.append({"path": str(raw_candidate), "name": name, "size_bytes": _dir_size_bytes(raw_candidate)})

    total_bytes = sum(t["size_bytes"] for t in targets)
    return {"root": str(root), "targets": targets, "total_bytes": total_bytes}


def clean_artifacts(root_path: Path | str, apply: bool = False) -> dict:
    """Scan workspace artifacts and delete them only when apply=True."""
    scan = scan_artifacts(root_path)
    root = Path(scan["root"])
    deleted_count = 0

    if apply:
        for item in scan["targets"]:
            raw_target = Path(item["path"])
            if _is_link_or_junction(raw_target):
                continue
            resolved = raw_target.resolve()
            if resolved.is_relative_to(root) and resolved != root and raw_target.exists():
                shutil.rmtree(raw_target)
                deleted_count += 1

    return {
        "root": scan["root"],
        "applied": bool(apply),
        "targets": scan["targets"],
        "total_bytes": scan["total_bytes"],
        "deleted_count": deleted_count,
    }
