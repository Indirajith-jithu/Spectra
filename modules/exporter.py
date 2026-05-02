import json
from datetime import datetime


def export_json(results: dict, analysis: dict = None) -> str:
    """Export all results as JSON string."""
    report = {
        "generated_at": datetime.now().isoformat(),
        "api": analysis.get("title", "API") if analysis else "API",
        "version": analysis.get("version", "") if analysis else "",
        "summary": _build_summary(results),
        "results": results,
    }
    return json.dumps(report, indent=2, default=str)


def export_html(results: dict, analysis: dict = None) -> str:
    """Export results as a styled HTML report."""
    api_title = analysis.get("title", "API") if analysis else "API"
    generated = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    summary = _build_summary(results)

    all_runs = []
    for key, val in results.items():
        if isinstance(val, list):
            for r in val:
                all_runs.append({**r, "endpoint": key})
        elif isinstance(val, dict):
            all_runs.append({**val, "endpoint": key})

    pass_rate = int(summary["passed"] / summary["total"] * 100) if summary["total"] else 0

    rows_html = ""
    for r in all_runs:
        status_cls = "pass" if r.get("passed") else "fail"
        status_txt = "PASS" if r.get("passed") else "FAIL"
        err = r.get("error", "")
        extracted = json.dumps(r.get("extracted", {})) if r.get("extracted") else "—"
        rows_html += f"""
        <tr class="{status_cls}-row">
            <td><span class="status-badge {status_cls}">{status_txt}</span></td>
            <td><code>{r.get('endpoint','')}</code></td>
            <td>{r.get('test_name','')}</td>
            <td><code>{r.get('status_code','—')}</code></td>
            <td><code>{r.get('expected_status','—')}</code></td>
            <td>{r.get('duration_ms','—')}ms</td>
            <td style="color:#f87171">{err}</td>
            <td style="font-size:12px"><code>{extracted}</code></td>
        </tr>"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>{api_title} — API Test Report</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: 'Segoe UI', sans-serif; background: #0a0a0f; color: #e8e8f0; padding: 40px; }}
  h1 {{ font-size: 32px; font-weight: 800; background: linear-gradient(135deg,#7c6cf8,#34d399);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent; margin-bottom: 8px; }}
  .meta {{ color: #6060a0; font-size: 14px; margin-bottom: 32px; }}
  .metrics {{ display: grid; grid-template-columns: repeat(4,1fr); gap: 16px; margin-bottom: 32px; }}
  .metric {{ background: #12121f; border: 1px solid #1e1e3a; border-radius: 12px; padding: 20px; text-align: center; }}
  .metric .val {{ font-size: 36px; font-weight: 800; }}
  .metric .lbl {{ color: #6060a0; font-size: 13px; margin-top: 4px; }}
  .pass-val {{ color: #34d399; }} .fail-val {{ color: #f87171; }} .total-val {{ color: #7c6cf8; }} .rate-val {{ color: #fbbf24; }}
  table {{ width: 100%; border-collapse: collapse; background: #12121f; border-radius: 12px; overflow: hidden; }}
  th {{ background: #1e1e3a; padding: 12px 16px; text-align: left; font-size: 12px; letter-spacing: 1px; text-transform: uppercase; color: #7c6cf8; }}
  td {{ padding: 12px 16px; border-bottom: 1px solid #1e1e3a; font-size: 13px; vertical-align: top; }}
  .pass-row:hover {{ background: #0d3321; }} .fail-row:hover {{ background: #2d0a0a; }}
  .status-badge {{ padding: 2px 8px; border-radius: 6px; font-size: 11px; font-weight: 700; font-family: monospace; }}
  .pass {{ background: #0d3321; color: #34d399; border: 1px solid #064e2e; }}
  .fail {{ background: #2d0a0a; color: #f87171; border: 1px solid #7f1d1d; }}
  code {{ background: #0f0f1a; padding: 2px 6px; border-radius: 4px; font-family: monospace; color: #c4b5fd; }}
</style>
</head>
<body>
  <h1>⚡ {api_title} — Test Report</h1>
  <div class="meta">Generated: {generated}</div>
  <div class="metrics">
    <div class="metric"><div class="val total-val">{summary['total']}</div><div class="lbl">Total Tests</div></div>
    <div class="metric"><div class="val pass-val">{summary['passed']}</div><div class="lbl">Passed</div></div>
    <div class="metric"><div class="val fail-val">{summary['failed']}</div><div class="lbl">Failed</div></div>
    <div class="metric"><div class="val rate-val">{pass_rate}%</div><div class="lbl">Pass Rate</div></div>
  </div>
  <table>
    <thead>
      <tr>
        <th>Status</th><th>Endpoint</th><th>Test Name</th>
        <th>Got</th><th>Expected</th><th>Duration</th><th>Error</th><th>Extracted</th>
      </tr>
    </thead>
    <tbody>{rows_html}</tbody>
  </table>
</body>
</html>"""


def _build_summary(results: dict) -> dict:
    all_runs = []
    for val in results.values():
        if isinstance(val, list):
            all_runs.extend(val)
        elif isinstance(val, dict):
            all_runs.append(val)
    total = len(all_runs)
    passed = sum(1 for r in all_runs if r.get("passed"))
    return {"total": total, "passed": passed, "failed": total - passed}
