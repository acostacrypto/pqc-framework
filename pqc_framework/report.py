"""Generate a self-contained HTML report from a persisted experiment."""

import html
import json
from pathlib import Path

from .analysis import analyze_run


def escape(value):
    return html.escape(str(value), quote=True)


def render_chart(group):
    """Render a per-group IQR and median, scaled from zero to its own Q3."""
    if group["median_ns"] is None:
        return '<span class="missing">No successful observations</span>'
    q1, median, q3 = group["q1_ns"], group["median_ns"], group["q3_ns"]
    scale = max(q3, 1)
    x1, xm, x3 = (10 + 240 * value / scale for value in (q1, median, q3))
    label = escape(f"Q1 {q1:g} ns, median {median:g} ns, Q3 {q3:g} ns")
    return (
        f'<svg viewBox="0 0 260 30" role="img" aria-label="{label}">'
        '<line x1="10" y1="15" x2="250" y2="15" stroke="#bbb"/>'
        f'<line x1="{x1:.2f}" y1="15" x2="{x3:.2f}" y2="15" '
        'stroke="#2563eb" stroke-width="6"/>'
        f'<circle cx="{xm:.2f}" cy="15" r="5" fill="#111827"/>'
        '</svg>'
    )


def render_html(summary, metadata):
    rows = []
    for group in summary["groups"]:
        ci = group["median_ci_95_ns"]
        values = (
            group["algorithm"], group["operation"], group["successful"],
            group["failed"], group["missing"], group["median_ns"],
            group["q1_ns"], group["q3_ns"], group["iqr_ns"],
            f"{ci[0]:g} – {ci[1]:g}" if ci is not None else "Not available",
        )
        cells = "".join(f"<td>{escape('—' if value is None else value)}</td>" for value in values)
        rows.append(f"<tr>{cells}<td>{render_chart(group)}</td></tr>")
    warnings = "".join(f"<li>{escape(warning)}</li>" for warning in summary["warnings"])
    method = escape(json.dumps(summary["method"], indent=2, ensure_ascii=False))
    environment = escape(json.dumps(metadata.get("environment"), indent=2, ensure_ascii=False))
    config = escape(json.dumps(metadata.get("config"), indent=2, ensure_ascii=False))
    failure = escape(json.dumps(metadata.get("failure"), indent=2, ensure_ascii=False))
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PQC benchmark report</title>
<style>
body {{ font: 16px/1.5 sans-serif; max-width: 1200px; margin: auto; padding: 1rem; color: #111827; }}
.warning {{ background: #fff3cd; padding: 1rem; }}
.table {{ overflow-x: auto; }}
table {{ border-collapse: collapse; width: 100%; }}
th, td {{ border: 1px solid #ddd; padding: .4rem; text-align: left; }}
svg {{ min-width: 180px; width: 100%; max-width: 260px; }}
pre {{ white-space: pre-wrap; overflow-wrap: anywhere; background: #f3f4f6; padding: 1rem; }}
</style>
</head>
<body>
<h1>PQC benchmark report</h1>
<p>Run: <code>{escape(summary["run_id"])}</code>. Status: <strong>{escape(summary["run_status"])}</strong>.</p>
<div class="warning"><strong>Interpretation limits</strong><ul>{warnings}</ul></div>
<h2>Results</h2>
<p>Times are in nanoseconds. Each graphic uses its own zero-to-Q3 scale:
blue is Q1–Q3, black is the median. Graphics are not on a common scale.
An absent confidence interval means fewer than 30 successful observations.</p>
<div class="table"><table>
<thead><tr><th>Algorithm</th><th>Operation</th><th>OK</th><th>Failed</th>
<th>Missing</th><th>Median</th><th>Q1</th><th>Q3</th><th>IQR</th><th>95% CI</th><th>IQR graphic</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div>
<h2>Method</h2><pre>{method}</pre>
<h2>Configuration</h2><pre>{config}</pre>
<h2>Environment</h2><pre>{environment}</pre>
<h2>Recorded failure</h2><pre>{failure}</pre>
<p>The underlying CSV and metadata remain in the original run directory.
The accompanying <code>summary.json</code> contains the computed statistics.</p>
</body></html>
"""


def generate_report(run_directory, output_directory, bootstrap_samples=2000, seed=0):
    """Create a new report directory; existing paths are never overwritten."""
    run_directory = Path(run_directory)
    output_directory = Path(output_directory)
    summary = analyze_run(run_directory, bootstrap_samples, seed)
    with (run_directory / "metadata.json").open(encoding="utf-8") as handle:
        metadata = json.load(handle)
    document = render_html(summary, metadata)
    output_directory.mkdir()
    with (output_directory / "summary.json").open("x", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)
        handle.write("\n")
    with (output_directory / "index.html").open("x", encoding="utf-8") as handle:
        handle.write(document)
    return {"directory": str(output_directory), "run_id": summary["run_id"]}
