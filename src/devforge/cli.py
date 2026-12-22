"""DevForge CLI argument parser and command dispatcher."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .cleaner import clean_artifacts
from .doctor import run_doctor
from .git_info import collect_git_summaries
from .report import build_html_report
from .scaffold import SUPPORTED_TEMPLATES, scaffold_project


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="devforge",
        description="DevForge — developer environment diagnostics, project scaffolder, and workspace automation CLI.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_doc = sub.add_parser("doctor", help="Check installed dev tools, Git config, and SSH public keys.")
    p_doc.add_argument("--json", action="store_true", help="Print output as JSON.")

    p_scaf = sub.add_parser("scaffold", help="Generate a starter Python, Node, or Web project.")
    p_scaf.add_argument("name", help="Project folder name (alphanumeric, '-', '_').")
    p_scaf.add_argument("--template", choices=SUPPORTED_TEMPLATES, default="python")
    p_scaf.add_argument("--dest", default=".", help="Parent directory for the new project.")
    p_scaf.add_argument("--force", action="store_true", help="Overwrite existing files if non-empty.")

    p_clean = sub.add_parser("clean-scan", help="Scan workspace for build/cache folders (dry-run by default).")
    p_clean.add_argument("path", nargs="?", default=".", help="Workspace directory to scan.")
    p_clean.add_argument("--apply", action="store_true", help="Delete matched artifact directories.")
    p_clean.add_argument("--json", action="store_true", help="Print output as JSON.")

    p_git = sub.add_parser("git-summary", help="Inspect git repositories in a workspace read-only.")
    p_git.add_argument("path", nargs="?", default=".", help="Repository or workspace folder.")
    p_git.add_argument("--json", action="store_true", help="Print output as JSON.")

    p_rep = sub.add_parser("report", help="Generate an HTML developer workstation report.")
    p_rep.add_argument("path", nargs="?", default=".", help="Workspace folder to summarize.")
    p_rep.add_argument("--out", default="devforge-report.html", help="Output HTML file path.")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "doctor":
            result = run_doctor()
            if args.json:
                print(json.dumps(result, indent=2))
            else:
                for tool in result["tools"]:
                    mark = "OK" if tool["installed"] else "MISSING"
                    print(f"[{mark}] {tool['name']}: {tool['path'] or '-'}")
                cfg = result["git_config"]
                print(f"Git user: {cfg.get('user_name') or 'unset'} <{cfg.get('user_email') or 'unset'}>")
                keys = ", ".join(result["ssh_public_keys"]) or "none"
                print(f"SSH public keys: {keys}")
                for warn in result["warnings"]:
                    print(f"WARN: {warn}")
            return 0

        if args.command == "scaffold":
            created = scaffold_project(args.name, destination=args.dest, template=args.template, force=args.force)
            print(f"Scaffolded {created['template']} project '{created['name']}' at {created['path']}")
            return 0

        if args.command == "clean-scan":
            result = clean_artifacts(args.path, apply=args.apply)
            if args.json:
                print(json.dumps(result, indent=2))
            else:
                mode = "APPLIED" if result["applied"] else "DRY-RUN"
                print(f"[{mode}] {len(result['targets'])} artifact dirs, {result['total_bytes']} bytes, {result['deleted_count']} deleted")
                for target in result["targets"]:
                    print(f"  - {target['path']} ({target['size_bytes']} bytes)")
            return 0

        if args.command == "git-summary":
            summaries = collect_git_summaries(args.path)
            if args.json:
                print(json.dumps(summaries, indent=2))
            else:
                if not summaries:
                    print("No Git repositories found.")
                for repo in summaries:
                    print(f"{repo['name']} ({repo['branch']}, dirty={repo['dirty_count']}): {repo['last_commit']}")
            return 0

        if args.command == "report":
            doctor_data = run_doctor()
            git_data = collect_git_summaries(args.path)
            clean_data = clean_artifacts(args.path, apply=False)
            html_doc = build_html_report(doctor_data, git_data, clean_data)
            out_path = Path(args.out).resolve()
            out_path.write_text(html_doc, encoding="utf-8")
            print(f"Generated report: {out_path}")
            return 0

    except (ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    return 0
