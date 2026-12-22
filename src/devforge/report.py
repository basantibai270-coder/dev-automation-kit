"""XSS-safe standalone HTML workstation report generator."""

from __future__ import annotations

import html


def _esc(val: object) -> str:
    return html.escape("" if val is None else str(val), quote=True)


def _format_bytes(size_bytes: int) -> str:
    if size_bytes < 1024:
        return f"{size_bytes} B"
    if size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    return f"{size_bytes / (1024 * 1024):.2f} MB"


def build_html_report(doctor_data: dict, git_data: list[dict], clean_data: dict) -> str:
    """Build a self-contained, HTML-escaped workstation health and repo summary report."""
    tool_rows = []
    for t in doctor_data.get("tools", []):
        badge = '<span class="ok">Installed</span>' if t.get("installed") else '<span class="miss">Missing</span>'
        tool_rows.append(
            f"<tr><td>{_esc(t.get('name'))}</td><td>{badge}</td>"
            f"<td><code>{_esc(t.get('path') or '-')}</code></td></tr>"
        )

    repo_rows = []
    for r in git_data:
        dirty = int(r.get("dirty_count") or 0)
        state_badge = '<span class="ok">Clean</span>' if dirty == 0 else f'<span class="warn">{dirty} modified</span>'
        repo_rows.append(
            f"<tr><td><strong>{_esc(r.get('name'))}</strong></td>"
            f"<td><code>{_esc(r.get('branch'))}</code></td>"
            f"<td>{state_badge}</td>"
            f"<td><code>{_esc(r.get('last_commit'))}</code></td></tr>"
        )
    if not repo_rows:
        repo_rows.append('<tr><td colspan="4" class="muted">No Git repositories found in scanned workspace.</td></tr>')

    warnings = doctor_data.get("warnings", [])
    warning_items = "".join(f"<li>{_esc(w)}</li>" for w in warnings) or "<li>All core developer checks passed.</li>"

    targets = clean_data.get("targets", [])
    clean_summary = (
        f"{len(targets)} cache/build folders detected ({_format_bytes(int(clean_data.get('total_bytes') or 0))})"
    )

    git_cfg = doctor_data.get("git_config", {})
    pub_keys = ", ".join(_esc(k) for k in doctor_data.get("ssh_public_keys", [])) or "None"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>DevForge Workstation Report</title>
  <style>
    body {{ font-family: system-ui, -apple-system, sans-serif; margin: 0; padding: 28px 20px; background: #0b1120; color: #f1f5f9; }}
    .wrap {{ max-width: 980px; margin: 0 auto; display: grid; gap: 18px; }}
    .card {{ background: #131c31; border: 1px solid rgba(148,163,184,.2); border-radius: 14px; padding: 18px; }}
    h1, h2 {{ margin: 0 0 12px; }}
    h1 {{ font-size: 1.5rem; }}
    h2 {{ font-size: 1.05rem; color: #cbd5e1; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.9rem; }}
    th, td {{ text-align: left; padding: 9px 10px; border-bottom: 1px solid rgba(148,163,184,.14); }}
    th {{ color: #94a3b8; font-size: 0.78rem; text-transform: uppercase; }}
    code {{ background: #0b1120; padding: 2px 6px; border-radius: 6px; font-size: 0.84em; }}
    .ok {{ color: #34d399; font-weight: 600; }}
    .warn {{ color: #fbbf24; font-weight: 600; }}
    .miss {{ color: #fb7185; font-weight: 600; }}
    .muted {{ color: #94a3b8; }}
    ul {{ margin: 0; padding-left: 18px; }}
  </style>
</head>
<body>
  <main class="wrap">
    <header class="card">
      <h1>DevForge Workstation Report</h1>
      <p class="muted">Workspace: <code>{_esc(clean_data.get('root'))}</code> · Clean scan: {_esc(clean_summary)}</p>
      <p class="muted">Git user: <code>{_esc(git_cfg.get('user_name') or 'unset')}</code> &lt;<code>{_esc(git_cfg.get('user_email') or 'unset')}</code>&gt; · SSH public keys: {pub_keys}</p>
    </header>
    <section class="card">
      <h2>Developer Toolchain</h2>
      <table><thead><tr><th>Tool</th><th>Status</th><th>Path</th></tr></thead><tbody>{''.join(tool_rows)}</tbody></table>
    </section>
    <section class="card">
      <h2>Git Repositories</h2>
      <table><thead><tr><th>Repository</th><th>Branch</th><th>Working Tree</th><th>Latest Commit</th></tr></thead><tbody>{''.join(repo_rows)}</tbody></table>
    </section>
    <section class="card">
      <h2>Diagnostics &amp; Hints</h2>
      <ul>{warning_items}</ul>
    </section>
  </main>
</body>
</html>
"""
