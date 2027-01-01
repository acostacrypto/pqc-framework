"""Generate an offline interactive dashboard for one benchmark run."""

import json
from pathlib import Path

from .analysis import analyze_run


def render_dashboard(summary):
    # JSON is embedded in an HTML script element, so escape HTML delimiters.
    payload = (
        json.dumps(summary, ensure_ascii=True, separators=(",", ":"))
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )
    template = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PQC benchmark dashboard</title>
<style>
body { font: 16px/1.5 sans-serif; max-width: 1200px; margin: auto; padding: 1rem; color: #111827; }
.warning { background: #fff3cd; padding: 1rem; }
label { display: inline-block; margin: 0 1rem 1rem 0; }
.table { overflow-x: auto; }
table { border-collapse: collapse; width: 100%; }
th, td { border: 1px solid #ddd; padding: .4rem; text-align: left; }
.track { position: relative; background: #e5e7eb; width: 200px; height: 12px; }
.range { position: absolute; background: #2563eb; height: 12px; }
.median { position: absolute; background: #111827; width: 3px; height: 16px; top: -2px; }
</style>
</head>
<body>
<h1>PQC benchmark dashboard</h1>
<p id="run"></p>
<div class="warning"><strong>Interpretation limits</strong><ul id="warnings"></ul></div>
<label>Algorithm <select id="algorithm"></select></label>
<label>Operation <select id="operation"></select></label>
<p id="count"></p>
<p>Times are nanoseconds. Each graphic uses its own zero-to-Q3 scale:
blue is Q1–Q3, black is the median. Do not compare bar lengths across groups.</p>
<div class="table"><table>
<thead><tr><th>Algorithm</th><th>Operation</th><th>OK</th><th>Failed</th><th>Missing</th>
<th>Median</th><th>Q1</th><th>Q3</th><th>IQR</th><th>95% CI</th><th>IQR graphic</th></tr></thead>
<tbody id="rows"></tbody></table></div>
<p>Intervals require at least 30 successful observations. Data, methods and assumptions are embedded locally.</p>
<h2>Method</h2><pre id="method"></pre>
<noscript>This dashboard requires JavaScript. Use the HTML report for a non-interactive alternative.</noscript>
<script type="application/json" id="data">__PQC_JSON__</script>
<script>
"use strict";
const summary = JSON.parse(document.getElementById("data").textContent);
const algorithm = document.getElementById("algorithm");
const operation = document.getElementById("operation");
const rows = document.getElementById("rows");
document.getElementById("run").textContent = "Run: " + summary.run_id + " | Status: " + summary.run_status;
document.getElementById("method").textContent = JSON.stringify(summary.method, null, 2);
for (const warning of summary.warnings) {
  const item = document.createElement("li");
  item.textContent = warning;
  document.getElementById("warnings").appendChild(item);
}
function populate(select, values) {
  const all = document.createElement("option");
  all.value = "";
  all.textContent = "All";
  select.appendChild(all);
  for (const value of [...new Set(values)].sort()) {
    const option = document.createElement("option");
    option.value = value;
    option.textContent = value;
    select.appendChild(option);
  }
}
populate(algorithm, summary.groups.map(group => group.algorithm));
populate(operation, summary.groups.map(group => group.operation));
function render() {
  rows.replaceChildren();
  const filtered = summary.groups.filter(group =>
    (!algorithm.value || group.algorithm === algorithm.value) &&
    (!operation.value || group.operation === operation.value));
  document.getElementById("count").textContent = "Showing " + filtered.length + " groups";
  for (const group of filtered) {
    const tr = document.createElement("tr");
    const ci = group.median_ci_95_ns === null ? "Not available" : group.median_ci_95_ns.join(" – ");
    for (const value of [group.algorithm, group.operation, group.successful, group.failed,
                         group.missing, group.median_ns, group.q1_ns, group.q3_ns, group.iqr_ns, ci]) {
      const td = document.createElement("td");
      td.textContent = value === null ? "—" : String(value);
      tr.appendChild(td);
    }
    const chartCell = document.createElement("td");
    if (group.median_ns !== null) {
      const max = Math.max(group.q3_ns, 1);
      const track = document.createElement("div");
      const range = document.createElement("div");
      const median = document.createElement("div");
      track.className = "track";
      track.setAttribute("role", "img");
      track.setAttribute("aria-label", "Q1 " + group.q1_ns + " ns, median " + group.median_ns + " ns, Q3 " + group.q3_ns + " ns");
      range.className = "range";
      range.style.left = (100 * group.q1_ns / max) + "%";
      range.style.width = (100 * (group.q3_ns - group.q1_ns) / max) + "%";
      median.className = "median";
      median.style.left = (100 * group.median_ns / max) + "%";
      track.appendChild(range);
      track.appendChild(median);
      chartCell.appendChild(track);
    } else {
      chartCell.textContent = "No successful observations";
    }
    tr.appendChild(chartCell);
    rows.appendChild(tr);
  }
}
algorithm.addEventListener("change", render);
operation.addEventListener("change", render);
render();
</script>
</body></html>
"""
    return template.replace("__PQC_JSON__", payload)


def generate_dashboard(run_directory, output, bootstrap_samples=2000, seed=0):
    """Analyze a run and write a new dashboard file without overwriting."""
    summary = analyze_run(run_directory, bootstrap_samples, seed)
    output = Path(output)
    with output.open("x", encoding="utf-8") as handle:
        handle.write(render_dashboard(summary))
    return {"file": str(output), "run_id": summary["run_id"]}
