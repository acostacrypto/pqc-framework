"""Generate an offline bilingual dashboard for one benchmark run."""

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
<title>PQC Benchmark Explorer</title>
<style>
:root { color-scheme: light; --ink:#152b3c; --muted:#526b77; --teal:#087f83; --line:#dbe7e7; --surface:#fff; }
* { box-sizing:border-box; }
body { margin:0; color:var(--ink); background:#f3f8f7; font:16px/1.55 system-ui,-apple-system,sans-serif; }
header { color:white; background:linear-gradient(125deg,#102c42,#075c63 70%,#159184); padding:2.4rem 1.2rem 2rem; }
.wrap { max-width:1250px; margin:auto; }
.top { display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:1rem; }
.brand { font-size:.8rem; font-weight:800; letter-spacing:.14em; text-transform:uppercase; color:#a6ede0; }
h1 { font-size:clamp(2rem,5vw,3.2rem); line-height:1.1; letter-spacing:-.035em; margin:.65rem 0; }
header p { max-width:54rem; color:#d2eae9; margin:.6rem 0; }
main { padding:1.5rem 1.2rem 3rem; }
.panel, .card { background:var(--surface); border:1px solid var(--line); border-radius:16px; box-shadow:0 8px 24px #183c3d0b; }
.panel { padding:1.35rem; margin-bottom:1.15rem; }
.cards { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:1rem; margin-bottom:1.15rem; }
.card { padding:1.1rem 1.25rem; }
.card strong { display:block; font-size:1.65rem; line-height:1.2; color:#086c70; }
.card span, .muted { color:var(--muted); font-size:.9rem; }
h2 { margin:.1rem 0 .35rem; font-size:1.25rem; letter-spacing:-.02em; }
h3 { margin:.2rem 0 .3rem; font-size:1rem; }
.intro { color:var(--muted); margin:.2rem 0 1rem; }
.notice { border-left:4px solid #deaa43; background:#fff9eb; }
.notice p { margin:.25rem 0; }
.filters { display:flex; flex-wrap:wrap; align-items:end; gap:.85rem; }
label { display:grid; gap:.35rem; font-weight:650; font-size:.9rem; }
select { border:1px solid #bbd1d0; border-radius:9px; background:white; color:var(--ink); padding:.6rem .75rem; font:inherit; min-width:150px; }
select:focus-visible, summary:focus-visible { outline:3px solid #48c5b8; outline-offset:2px; }
.lang { color:white; }
.table { overflow-x:auto; border:1px solid var(--line); border-radius:12px; }
table { border-collapse:collapse; width:100%; min-width:920px; font-size:.88rem; }
th, td { border-bottom:1px solid #e9f0ef; padding:.75rem .65rem; text-align:left; vertical-align:middle; }
th { background:#f1f7f6; color:#496671; font-size:.72rem; text-transform:uppercase; letter-spacing:.04em; }
tr:last-child td { border-bottom:0; }
td:first-child { font-weight:700; }
.track { position:relative; background:#e2eeee; width:150px; height:10px; border-radius:10px; }
.range { position:absolute; background:#19a59b; height:10px; border-radius:10px; }
.median { position:absolute; background:#163f55; width:3px; height:16px; top:-3px; border-radius:2px; }
.legend { display:flex; flex-wrap:wrap; gap:1rem; margin:.8rem 0; color:var(--muted); font-size:.85rem; }
.swatch { display:inline-block; width:14px; height:8px; background:#19a59b; border-radius:4px; margin-right:.3rem; }
.swatch.dot { width:4px; height:13px; vertical-align:middle; background:#163f55; }
.glossary { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:1rem; }
.glossary p { margin:.2rem 0; color:var(--muted); font-size:.9rem; }
details { border-top:1px solid var(--line); padding:.8rem 0; }
summary { cursor:pointer; font-weight:700; }
pre { overflow:auto; white-space:pre-wrap; word-break:break-word; color:#456; font-size:.8rem; }
footer { color:var(--muted); font-size:.85rem; text-align:center; padding:1rem; }
@media(max-width:700px) { .cards,.glossary { grid-template-columns:1fr; } header { padding-top:1.5rem; } .filters label { width:100%; } }
</style>
</head>
<body>
<header><div class="wrap">
<div class="top"><span class="brand">PQC / Benchmark Explorer</span>
<label class="lang"><span data-i18n="language">Language / Idioma</span>
<select id="language"><option value="en">English</option><option value="es">Español</option></select></label></div>
<h1 data-i18n="title">A clearer look at cryptographic performance</h1>
<p data-i18n="subtitle">Explore how long operations took in this experiment, one algorithm at a time.</p>
<p id="run"></p>
</div></header>
<main class="wrap">
<section class="cards" aria-label="Summary">
<div class="card"><strong id="algorithm-count">0</strong><span data-i18n="algorithms">Algorithms in this run</span></div>
<div class="card"><strong id="operation-count">0</strong><span data-i18n="operations">Operation types in this run</span></div>
<div class="card"><strong id="count">0</strong><span data-i18n="matching">Groups matching your filters</span></div>
</section>
<section class="panel notice">
<h2 data-i18n="readFirst">Before you compare</h2>
<p data-i18n="caution">A shorter time means a faster measured operation on this machine—not a more secure algorithm. Different algorithms and settings are not automatically equivalent.</p>
<details><summary data-i18n="limitations">Experiment limitations</summary><ul id="warnings"></ul></details>
</section>
<section class="panel">
<h2 data-i18n="explore">Explore the measurements</h2>
<p class="intro" data-i18n="filterHelp">Choose a category first. KEMs and signatures are shown separately because they perform different tasks.</p>
<div class="filters">
<label><span data-i18n="category">Category</span><select id="category"></select></label>
<label><span data-i18n="algorithm">Algorithm</span><select id="algorithm"></select></label>
<label><span data-i18n="operation">Operation</span><select id="operation"></select></label>
</div>
<p id="category-description" class="muted"></p>
<div class="legend"><span><i class="swatch"></i><span data-i18n="middleHalf">Middle 50% of timings (Q1–Q3)</span></span>
<span><i class="swatch dot"></i><span data-i18n="typical">Median (middle value)</span></span></div>
<p class="muted" data-i18n="scaleWarning">Each graphic has its own scale: use the numbers, not bar lengths, to compare rows. Times are in microseconds (µs); 1 µs = 1,000 ns.</p>
<div class="table"><table>
<thead><tr>
<th data-i18n="algorithm">Algorithm</th><th data-i18n="operation">Operation</th>
<th data-i18n="ok">Successful</th><th data-i18n="failed">Failed</th><th data-i18n="missing">Missing</th>
<th data-i18n="median">Median (µs)</th><th>Q1 (µs)</th><th>Q3 (µs)</th>
<th data-i18n="iqr">IQR (µs)</th><th data-i18n="ci">95% interval (µs)</th><th data-i18n="spread">Timing spread</th>
</tr></thead><tbody id="rows"></tbody></table></div>
<p id="empty" class="muted" hidden data-i18n="empty">No groups match these filters.</p>
</section>
<section class="panel">
<h2 data-i18n="guide">A quick guide</h2>
<div class="glossary">
<div><h3 data-i18n="guideOps">What is an operation?</h3><p data-i18n="guideOpsText">Key generation creates keys. KEMs encapsulate and decapsulate a shared secret; signatures sign a message and verify it.</p></div>
<div><h3 data-i18n="guideMedian">What is the median?</h3><p data-i18n="guideMedianText">The middle timing when observations are sorted. Half of the measured times lie on each side.</p></div>
<div><h3 data-i18n="guideSpread">What do Q1, Q3 and IQR mean?</h3><p data-i18n="guideSpreadText">Q1 and Q3 bound the middle half of timings; IQR is Q3 minus Q1, a measure of spread.</p></div>
<div><h3 data-i18n="guideCI">What is the 95% interval?</h3><p data-i18n="guideCIText">A bootstrap estimate of uncertainty in the median, not a range containing 95% of timings. It needs at least 30 successful observations and assumptions that may not hold.</p></div>
<div><h3 data-i18n="guideCounts">Why failed or missing?</h3><p data-i18n="guideCountsText">Failed attempts did not produce valid timings. Missing ones were not recorded, for example after an interrupted run.</p></div>
<div><h3 data-i18n="guideLimits">Can I compare any rows?</h3><p data-i18n="guideLimitsText">Only interpret differences in context: hardware, library versions, operation, parameters and system load can all matter.</p></div>
</div>
<details><summary data-i18n="technical">Technical method</summary><pre id="method"></pre></details>
</section>
<noscript>This dashboard requires JavaScript. / Este panel requiere JavaScript.</noscript>
</main><footer data-i18n="footer">Local experiment · No data is sent anywhere</footer>
<script type="application/json" id="data">__PQC_JSON__</script>
<script>
"use strict";
const summary = JSON.parse(document.getElementById("data").textContent);
const category = document.getElementById("category");
const algorithm = document.getElementById("algorithm");
const operation = document.getElementById("operation");
const language = document.getElementById("language");
const rows = document.getElementById("rows");
const translations = {
 en: {
  language:"Language / Idioma", title:"A clearer look at cryptographic performance",
  subtitle:"Explore how long operations took in this experiment, one algorithm at a time.",
  algorithms:"Algorithms in this category", operations:"Operation types in this category", matching:"Groups matching your filters",
  readFirst:"Before you compare", caution:"A shorter time means a faster measured operation on this machine—not a more secure algorithm. Different algorithms and settings are not automatically equivalent.",
  limitations:"Experiment limitations", explore:"Explore the measurements", filterHelp:"Choose a category first. KEMs and signatures are shown separately because they perform different tasks.",
  category:"Category", kem:"Key encapsulation (KEM)", signature:"Digital signatures", unknown:"Other / unclassified",
  kemDescription:"KEMs establish a shared secret. Their operation timings should be interpreted within this category.",
  signatureDescription:"Digital signatures authenticate messages. Their operation timings should be interpreted within this category.",
  unknownDescription:"The category could not be established from this run's metadata; these results are shown separately.",
  algorithm:"Algorithm", operation:"Operation", middleHalf:"Middle 50% of timings (Q1–Q3)", typical:"Median (middle value)",
  scaleWarning:"Each graphic has its own scale: use the numbers, not bar lengths, to compare rows. Times are in microseconds (µs); 1 µs = 1,000 ns.",
  ok:"Successful", failed:"Failed", missing:"Missing", median:"Median (µs)", iqr:"IQR (µs)", ci:"95% interval (µs)", spread:"Timing spread",
  empty:"No groups match these filters.", guide:"A quick guide", guideOps:"What is an operation?",
  guideOpsText:"Key generation creates keys. KEMs encapsulate and decapsulate a shared secret; signatures sign a message and verify it.",
  guideMedian:"What is the median?", guideMedianText:"The middle timing when observations are sorted. Half of the measured times lie on each side.",
  guideSpread:"What do Q1, Q3 and IQR mean?", guideSpreadText:"Q1 and Q3 bound the middle half of timings; IQR is Q3 minus Q1, a measure of spread.",
  guideCI:"What is the 95% interval?", guideCIText:"A bootstrap estimate of uncertainty in the median, not a range containing 95% of timings. It needs at least 30 successful observations and assumptions that may not hold.",
  guideCounts:"Why failed or missing?", guideCountsText:"Failed attempts did not produce valid timings. Missing ones were not recorded, for example after an interrupted run.",
  guideLimits:"Can I compare any rows?", guideLimitsText:"Only interpret differences in context: hardware, library versions, operation, parameters and system load can all matter.",
  technical:"Technical method", footer:"Local experiment · No data is sent anywhere", all:"All",
  run:"Run", status:"Status", completed:"Completed", running:"Running", statusFailed:"Failed", unavailable:"Not available", noData:"No successful observations",
  keygen:"Key generation", encaps:"Encapsulation", decaps:"Decapsulation", sign:"Sign", verify:"Verify",
  warning0:"Independence and identical distribution are not verified; serial correlation or drift can invalidate intervals.",
  warning1:"Bootstrap intervals quantify sampling variability, not systematic error or security.",
  warning2:"Incomplete groups and shared CI hardware require particular care when interpreting results."
 },
 es: {
  language:"Idioma / Language", title:"Una mirada más clara al rendimiento criptográfico",
  subtitle:"Explora cuánto tardaron las operaciones en este experimento, algoritmo por algoritmo.",
  algorithms:"Algoritmos en esta categoría", operations:"Tipos de operación en esta categoría", matching:"Grupos que coinciden con los filtros",
  readFirst:"Antes de comparar", caution:"Un tiempo menor indica una operación más rápida en esta máquina, no un algoritmo más seguro. Los algoritmos y sus parámetros no son automáticamente equivalentes.",
  limitations:"Limitaciones del experimento", explore:"Explora las mediciones", filterHelp:"Elige primero una categoría. Los KEM y las firmas se muestran por separado porque realizan tareas diferentes.",
  category:"Categoría", kem:"Encapsulación de claves (KEM)", signature:"Firmas digitales", unknown:"Otros / sin clasificar",
  kemDescription:"Los KEM establecen un secreto compartido. Interpreta sus tiempos dentro de esta categoría.",
  signatureDescription:"Las firmas digitales autentican mensajes. Interpreta sus tiempos dentro de esta categoría.",
  unknownDescription:"No se pudo identificar la categoría en los metadatos; estos resultados se muestran por separado.",
  algorithm:"Algoritmo", operation:"Operación", middleHalf:"50 % central de los tiempos (Q1–Q3)", typical:"Mediana (valor central)",
  scaleWarning:"Cada gráfico tiene su propia escala: compara las cifras, no la longitud de las barras. Los tiempos están en microsegundos (µs); 1 µs = 1.000 ns.",
  ok:"Correctas", failed:"Fallidas", missing:"Faltantes", median:"Mediana (µs)", iqr:"RIC (µs)", ci:"Intervalo del 95 % (µs)", spread:"Dispersión de tiempos",
  empty:"Ningún grupo coincide con estos filtros.", guide:"Guía rápida", guideOps:"¿Qué es una operación?",
  guideOpsText:"La generación crea claves. Los KEM encapsulan y decapsulan un secreto compartido; las firmas firman un mensaje y lo verifican.",
  guideMedian:"¿Qué es la mediana?", guideMedianText:"Es el tiempo central al ordenar las observaciones. La mitad de los tiempos medidos queda a cada lado.",
  guideSpread:"¿Qué significan Q1, Q3 y RIC?", guideSpreadText:"Q1 y Q3 delimitan la mitad central de los tiempos; el RIC es Q3 menos Q1 y mide su dispersión.",
  guideCI:"¿Qué es el intervalo del 95 %?", guideCIText:"Es una estimación bootstrap de la incertidumbre de la mediana, no un rango que contenga el 95 % de los tiempos. Requiere al menos 30 observaciones correctas y supuestos que podrían no cumplirse.",
  guideCounts:"¿Por qué hay datos fallidos o faltantes?", guideCountsText:"Los intentos fallidos no produjeron tiempos válidos. Los faltantes no se registraron, por ejemplo si se interrumpió la ejecución.",
  guideLimits:"¿Puedo comparar cualquier fila?", guideLimitsText:"Interpreta las diferencias en su contexto: influyen el hardware, las versiones de biblioteca, la operación, los parámetros y la carga.",
  technical:"Método técnico", footer:"Experimento local · No se envían datos a ningún lugar", all:"Todos",
  run:"Ejecución", status:"Estado", completed:"Completada", running:"En curso", statusFailed:"Fallida", unavailable:"No disponible", noData:"Sin observaciones correctas",
  keygen:"Generación de claves", encaps:"Encapsulación", decaps:"Decapsulación", sign:"Firma", verify:"Verificación",
  warning0:"No se verifica la independencia ni la distribución idéntica; la correlación temporal o los cambios de condiciones pueden invalidar los intervalos.",
  warning1:"Los intervalos bootstrap cuantifican la variabilidad de muestreo, no el error sistemático ni la seguridad.",
  warning2:"Los grupos incompletos y las máquinas compartidas de CI requieren especial cuidado al interpretar los resultados."
 }
};
const warningKeys = [
 "Independence and identical distribution are not verified; serial correlation or drift can invalidate intervals.",
 "Bootstrap intervals quantify sampling variability, not systematic error or security.",
 "Incomplete groups and shared CI hardware require particular care when interpreting results."
];
function t(key) { return translations[language.value][key] || key; }
function operationName(value) { return t(value) + " (" + value + ")"; }
function formatTime(value) {
  if (value === null) return "—";
  if (value > 0 && value < 1) return "<0.001";
  return new Intl.NumberFormat(language.value === "es" ? "es-ES" : "en-US", {maximumFractionDigits:3}).format(value / 1000);
}
function populate(select, values, isOperation) {
  const current = select.value;
  select.replaceChildren();
  const all = document.createElement("option");
  all.value = ""; all.textContent = t("all"); select.appendChild(all);
  for (const value of [...new Set(values)].sort()) {
    const option = document.createElement("option");
    option.value = value; option.textContent = isOperation ? operationName(value) : value;
    select.appendChild(option);
  }
  select.value = current;
}
function render() {
  rows.replaceChildren();
  const categoryGroups = summary.groups.filter(group => (group.family || "unknown") === category.value);
  const filtered = categoryGroups.filter(group =>
    (!algorithm.value || group.algorithm === algorithm.value) &&
    (!operation.value || group.operation === operation.value));
  document.getElementById("algorithm-count").textContent = String(new Set(categoryGroups.map(g => g.algorithm)).size);
  document.getElementById("operation-count").textContent = String(new Set(categoryGroups.map(g => g.operation)).size);
  document.getElementById("category-description").textContent = t(category.value + "Description");
  document.getElementById("count").textContent = String(filtered.length);
  document.getElementById("empty").hidden = filtered.length !== 0;
  for (const group of filtered) {
    const tr = document.createElement("tr");
    const ci = group.median_ci_95_ns === null ? t("unavailable") :
      group.median_ci_95_ns.map(formatTime).join(" – ");
    const values = [group.algorithm, operationName(group.operation), group.successful, group.failed,
      group.missing, formatTime(group.median_ns), formatTime(group.q1_ns),
      formatTime(group.q3_ns), formatTime(group.iqr_ns), ci];
    for (const value of values) {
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
      track.className = "track"; track.setAttribute("role", "img");
      track.setAttribute("aria-label", "Q1 " + formatTime(group.q1_ns) + " µs, " + t("median") + " " + formatTime(group.median_ns) + ", Q3 " + formatTime(group.q3_ns) + " µs");
      range.className = "range"; range.style.left = (100 * group.q1_ns / max) + "%";
      range.style.width = (100 * (group.q3_ns - group.q1_ns) / max) + "%";
      median.className = "median"; median.style.left = (100 * group.median_ns / max) + "%";
      track.appendChild(range); track.appendChild(median); chartCell.appendChild(track);
    } else { chartCell.textContent = t("noData"); }
    tr.appendChild(chartCell); rows.appendChild(tr);
  }
}
function setLanguage() {
  document.documentElement.lang = language.value;
  for (const element of document.querySelectorAll("[data-i18n]")) element.textContent = t(element.dataset.i18n);
  const statusKey = summary.run_status === "failed" ? "statusFailed" : summary.run_status;
  document.getElementById("run").textContent = t("run") + ": " + summary.run_id + " · " + t("status") + ": " + t(statusKey);
  document.getElementById("method").textContent = JSON.stringify(summary.method, null, 2);
  const warningList = document.getElementById("warnings");
  warningList.replaceChildren();
  for (const warning of summary.warnings) {
    const item = document.createElement("li");
    const index = warningKeys.indexOf(warning);
    item.textContent = index >= 0 ? t("warning" + index) : warning;
    warningList.appendChild(item);
  }
  const currentCategory = category.value;
  const families = ["kem", "signature", "unknown"].filter(family =>
    summary.groups.some(group => (group.family || "unknown") === family));
  category.replaceChildren();
  for (const family of families) {
    const option = document.createElement("option");
    option.value = family; option.textContent = t(family); category.appendChild(option);
  }
  category.value = families.includes(currentCategory) ? currentCategory : (families[0] || "");
  populateCategoryFilters();
  render();
}
function populateCategoryFilters() {
  const groups = summary.groups.filter(group => (group.family || "unknown") === category.value);
  populate(algorithm, groups.map(group => group.algorithm), false);
  populate(operation, groups.map(group => group.operation), true);
}
category.addEventListener("change", () => {
  algorithm.value = ""; operation.value = "";
  populateCategoryFilters(); render();
});
algorithm.addEventListener("change", render);
operation.addEventListener("change", render);
language.addEventListener("change", setLanguage);
setLanguage();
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
