# DevForge — Developer Tools & Automation Kit Design

**Date:** 2026-12-21
**Goal:** Build a zero-dependency Python 3 developer environment diagnostic, project scaffolding, safe workspace artifact cleaner, git status overview, and HTML report generator CLI (`devforge`).

## Goals, Non-Goals, Anti-Goals
- **Goals:**
  - `doctor`: Inspect local developer toolchain (`git`, `node`, `npm`, `python`, `gh`, `code`), Git author config, and public SSH key presence (`~/.ssh/*.pub`, never reading private keys), supporting `--json`.
  - `scaffold`: Create starter `python`, `node`, or `web` projects inside a target directory with `.gitignore`, `README.md`, code, and runnable test file; validates project name strictly (`[a-zA-Z0-9_-]+`) and refuses path traversal or overwriting non-empty targets without `--force`.
  - `clean-scan`: Find workspace build/cache directories (`node_modules`, `__pycache__`, `.pytest_cache`, `dist`, `build`) with exact byte sizes in **safe dry-run mode by default**, deleting only when `--apply` is explicitly passed and rejecting dangerous root/system paths.
  - `git-summary`: Inspect one or more git repositories read-only (branch, dirty count, latest commit).
  - `report`: Generate an XSS-safe standalone HTML workstation report (`html.escape` on all dynamic values).
- **Non-Goals:** Installing system software silently, reading private keys/tokens, or executing arbitrary remote scripts.
- **Anti-Goals:** Destructive defaults (`clean-scan` deleting without `--apply`), unsafe path traversal in `scaffold`, or raw HTML injection in `report`.

## Architecture
- `src/devforge/doctor.py`: Toolchain & Git config probe (`run_doctor`).
- `src/devforge/scaffold.py`: Safe project template scaffolder (`validate_project_name`, `scaffold_project`).
- `src/devforge/cleaner.py`: Workspace artifact scanner & opt-in cleaner (`scan_artifacts`, `clean_artifacts`).
- `src/devforge/git_info.py`: Read-only multi-repo git summary (`collect_git_summaries`).
- `src/devforge/report.py`: XSS-safe HTML dashboard generator (`build_html_report`).
- `src/devforge/cli.py` & `src/devforge/__main__.py`: Argument parser and CLI entrypoint (`python -m devforge ...`).
- `tests/*.py`: Full `unittest` test suite (`python -m unittest discover -s tests -v`).
