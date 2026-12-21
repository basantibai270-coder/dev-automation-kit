# DevForge Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build and test the zero-dependency Python 3 DevForge developer tools & automation CLI using strict TDD.

**Tech Stack:** Python 3.12 standard library only (`argparse`, `pathlib`, `subprocess`, `shutil`, `json`, `html`, `unittest`).

**Spec:** `docs/superpowers/specs/2026-12-21-dev-automation-kit-design.md`

## Global Constraints
- Zero external third-party dependencies (`python -m unittest discover -s tests -v`).
- Never read private SSH keys (`id_*` without `.pub`) or credential files.
- `clean-scan` defaults strictly to dry-run; deletion happens only with explicit `--apply` and refuses filesystem roots or home root itself.
- `scaffold` rejects path separators / `..` / invalid characters in project names.
- `report` escapes every dynamic field with `html.escape(..., quote=True)`.

## Review Focus
- `scaffold` given `../escape` or `.` or empty project name must fail cleanly with ValueError / exit 1 without writing outside destination.
- `clean_artifacts` given `/` or `C:\` or home directory directly must refuse rather than scanning/deleting system folders, and symlinked cache dirs must not traverse outside root.
- `run_doctor` when tools are missing (`which` returns `None`) or `git config` returns non-zero must gracefully report `missing` without crashing.
- `collect_git_summaries` on a directory containing non-git folders and a valid repo with zero commits (unborn HEAD) must report cleanly without `subprocess` crash.
- `build_html_report` given repo/folder names containing `<script>alert(1)</script>` must HTML-escape all outputs safely.

---

### Task 1: Doctor & Git Summary (`src/devforge/doctor.py`, `src/devforge/git_info.py`)
- [ ] Write failing tests for missing/present tools, SSH `.pub`-only detection, unborn-HEAD git repo, dirty git repo, and non-git directories
- [ ] Verify RED, implement modules, verify GREEN, commit

### Task 2: Scaffolder & Safe Artifact Cleaner (`src/devforge/scaffold.py`, `src/devforge/cleaner.py`)
- [ ] Write failing tests for valid/invalid project names, dry-run vs `--apply` cleanup, root-path refusal, and template validity
- [ ] Verify RED, implement modules, verify GREEN, commit

### Task 3: HTML Report, CLI & Docs (`src/devforge/report.py`, `src/devforge/cli.py`, `src/devforge/__main__.py`, `README.md`)
- [ ] Write failing tests for XSS escaping in HTML report and end-to-end CLI subcommands (`doctor --json`, `scaffold`, `clean-scan`, `git-summary`, `report`)
- [ ] Verify RED, implement modules + README, verify full suite GREEN, commit
