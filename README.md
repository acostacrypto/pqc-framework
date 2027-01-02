# PQC Framework

An experimental framework for reproducible performance benchmarking of
post-quantum key encapsulation mechanisms and digital signatures.

The project is at an early stage: the benchmark runner, statistical summary
and a basic automated HTML report are available.

## Planned scope

- Measure key generation, encapsulation and decapsulation for KEMs, and key
  generation, signing and verification for signature algorithms.
- Record individual observations and environment metadata for reproducibility.
- Produce statistical summaries and an automated report.
- Support at least four available algorithms with at least 30 measured
  repetitions per operation in the initial release.

Algorithm availability depends on the installed library version and build
configuration. Performance measurements do not establish security.

## Reproduce from a clean clone

Requirements: Git, Docker with BuildKit, network access during the build, and a
POSIX-like shell. The following commands run locally; no cloud service is
required. The first build can take several minutes.

```sh
git clone https://github.com/acostacrypto/pqc-framework.git
cd pqc-framework
docker build -t pqc-framework:local .
mkdir -p results
docker run --rm --network none --user "$(id -u):$(id -g)" \
  -v "$PWD:/work" -w /work pqc-framework:local \
  python3 -m pqc_framework run --output results
```

The final command prints a JSON object with a `run_id` and `directory`. It
defaults to every enabled variant of the selected families, five warmups and
100 measured repetitions per operation. With the pinned library this is 34
variants, 102 operation groups and 10,200 successful observations if the run
completes. This full experiment can take substantial time and memory. Use the
printed ID in the following command, replacing `RUN_ID`:

```sh
docker run --rm --network none --user "$(id -u):$(id -g)" \
  -v "$PWD:/work" -w /work pqc-framework:local \
  python3 -m pqc_framework report results/RUN_ID --output results/report-RUN_ID
```

Open `results/report-RUN_ID/index.html`; the original observations and metadata
are in `results/RUN_ID/`, and the report's `summary.json` contains the
computed statistics. The report destination must not already exist. Both
measurement and report generation work without network access after building.
The project ignores `results/` in Git.

The previous four-algorithm flow was verified on `linux/amd64` from a local
clean clone using Docker build cache, including tests and 360 observations. It has not been
verified on other architectures or independently by a third party. Caching
and unpinned system packages mean that this check does not establish
bit-for-bit reproducibility of the image.

## Default algorithm selection

By default, the runner selects every enabled `ML-KEM`, `BIKE`, `HQC` and
`Classic-McEliece` KEM, and every enabled `ML-DSA` and **pure** `SLH-DSA`
signature variant. This includes the Classic McEliece `f` variants and all
available SLH-DSA pure SHA2/SHAKE, 128/192/256 and small/fast variants;
SLH-DSA prehash variants are not selected by default. The exact list depends
on the installed library; if an entire default family is unavailable, the
command fails instead of silently omitting it.
The 0.17 external-μ ML-DSA variants are also excluded from the default
message-based benchmark.

The selection is not a ranking or a claim that different parameter sets are
equivalent. Classic McEliece key generation can take substantially longer and
use larger keys; select fewer algorithms for a shorter run.

These names were verified against the pinned liboqs 0.16.0 build. To list all
mechanisms enabled in a locally built environment, run:

```sh
docker build -t pqc-framework:local .
docker run --rm --network none pqc-framework:local python3 -c \
  'import oqs; print("KEM:", *oqs.get_enabled_kem_mechanisms(), sep="\n"); print("Signatures:", *oqs.get_enabled_sig_mechanisms(), sep="\n")'
```

An enabled mechanism may differ between builds or versions. Availability and a
successful functional test do not establish security or production readiness.

## Validate a benchmark configuration

The CLI can validate settings without running benchmarks or creating an output
directory. With the environment built as above:

```sh
docker run --rm --network none -v "$PWD:/work:ro" -w /work \
  pqc-framework:local python3 -m pqc_framework validate-config
```

Use `--algorithm` and `--operation` repeatedly to select entries, and
`--repetitions`, `--warmup` and `--output` to configure the run. For example,
append `--algorithm ML-KEM-768 --operation encaps --repetitions 30`.
Operations are applied only to compatible selected algorithms; a selection
with no applicable operation for an algorithm, or an unused operation, fails.
The output path is checked for directory conflicts; write permissions are
checked when an actual run creates its output.

## Run benchmarks

For example, execute all default variants with 100 measured repetitions
and five warmups per operation:

```sh
mkdir -p results
docker run --rm --network none --user "$(id -u):$(id -g)" \
  -v "$PWD:/work" -w /work pqc-framework:local \
  python3 -m pqc_framework run --output results
```

Use the same selection options as `validate-config`. Each run creates a unique
directory containing `observations.csv` and `metadata.json`. Warmups are not
stored as observations. Metadata records the configuration, software versions,
available algorithms, environment details, run status and any failure category.
No keys, shared secrets or exception messages are stored. A failed operation
stops the run, records the failure and returns a nonzero exit status; an
interrupted run may remain marked `running`. CPU frequency and turbo are not
controlled or automatically captured; cgroup v2 limits are recorded when
visible but are not controlled or guaranteed to represent all effective
limits. Results require further analysis and are not comparable without
considering environment and methodology.

The environment metadata also includes hashes of accessible project source
files, the Python executable, binding files, the native liboqs path reported
by the binding, and the OpenSSL CLI; it records selected installed system
package versions and library-reported versions when available. Declared OQS
source references are environment values, not independent proof of binary
provenance. A path and its current file hash do not prove which bytes were
loaded if files change after loading. Unavailable information is `null`;
package lists and hashes are not a complete software bill of materials.

## Analyze a run

Pass a run directory to the analysis command. It reads the original CSV and
metadata without modifying them, and prints a JSON summary to standard output:

```sh
docker run --rm --network none -v "$PWD:/work:ro" -w /work \
  pqc-framework:local python3 -m pqc_framework analyze results/RUN_ID
```

The summary reports successful, failed and missing observations, the median,
quartiles and IQR for each configured operation. With at least 30 successful
observations it also reports a 95% percentile bootstrap interval for the median
(2,000 resamples by default; set `--bootstrap-samples` and `--seed` to change
the procedure). Quartiles use linear interpolation at `(n - 1) * p`. Smaller
samples have no reported confidence interval. The bootstrap assumes independent,
identically distributed observations; this tool does not verify those
assumptions, and time drift or serial correlation can invalidate intervals.
Intervals do not account for systematic error or assess security. Incomplete
runs are labeled and must not be interpreted as complete experiments.

## Generate a report

Create a new report directory from a completed or incomplete run:

```sh
docker run --rm --network none --user "$(id -u):$(id -g)" \
  -v "$PWD:/work" -w /work pqc-framework:local \
  python3 -m pqc_framework report results/RUN_ID --output results/report-RUN_ID
```

Open `results/report-RUN_ID/index.html` locally. It contains a table, per-group
IQR graphics, run status, configuration, environment, statistical method and
interpretation warnings. The graphics use independent scales, so compare the
numeric values rather than their lengths. The directory also contains the
computed `summary.json`. Existing output paths are never overwritten; the
parent directory must already exist. Use `--bootstrap-samples` and `--seed`
to reproduce a particular analysis.

## Compare runs

Compare a baseline against one or more other persisted runs:

```sh
docker run --rm --network none -v "$PWD:/work:ro" -w /work \
  pqc-framework:local python3 -m pqc_framework compare results/BASELINE_ID results/CANDIDATE_ID
```

The command prints JSON with each run's configuration and environment and
descriptive median changes for matching algorithm/operation groups. Incomplete,
failed, empty or unmatched groups have no calculated difference; a zero
baseline has no percentage change. Comparisons are not significance tests or
evidence that hardware or library changes caused a difference. Review versions,
message, settings, load, CPU controls and sampling conditions before drawing
conclusions. The output includes potentially sensitive environment metadata;
review it before sharing.

For the pinned amd64 liboqs 0.16 and 0.17 profiles and an initial comparison
procedure, see [docs/version-comparison.md](docs/version-comparison.md).

## Interactive dashboard

Generate a self-contained HTML dashboard from an existing run:

```sh
docker run --rm --network none --user "$(id -u):$(id -g)" \
  -v "$PWD:/work" -w /work pqc-framework:local \
  python3 -m pqc_framework dashboard results/RUN_ID --output results/dashboard-RUN_ID.html
```

Open the file locally in a browser with JavaScript enabled. Choose English or
Spanish and explore KEMs and signatures in separate categories; within each,
filter by algorithm and operation to see medians, quartiles, confidence
intervals and counts.
Graphics use independent scales and must not be compared by bar length.
The output file must not already exist. The dashboard embeds the statistical
summary and warnings, works offline, and makes no performance or security
claims beyond the observed data. Its method and sampling limitations are the
same as the analysis command.

## KEM measurement component

The experimental Python component `pqc_framework.kem.benchmark_kem` measures
key generation, encapsulation or decapsulation separately using liboqs. Each
iteration prepares inputs before the timed operation and checks the complete
KEM round trip afterward; warmups are discarded and a failed check aborts the
call. Durations are measured with `perf_counter_ns` and include Python binding
overhead. The component returns individual durations in memory; the `run`
command persists them with metadata.

## Signature measurement component

`pqc_framework.signature.benchmark_signature` separately measures key
generation, signing or verification with liboqs. Each iteration prepares
inputs outside the timed operation and checks verification afterward; for
the verification benchmark the verification call itself is timed and its
boolean result is checked afterward. Warmups are discarded. The fixed,
non-secret default message is `b"PQC benchmark message"`; its length and
contents must be recorded when comparing measurements. Durations include
Python binding overhead and are returned in memory to the runner.

## Current environment

The repository currently contains a container build recipe with Python,
OpenSSL, liboqs, oqs-provider and liboqs-python. The binding is installed in
`/opt/venv` and loads only `/opt/ossl/lib/liboqs.so`; if that library is
missing, the import fails instead of downloading another copy.

| Component | Version and source | Upstream license |
| --- | --- | --- |
| Ubuntu and system packages | Ubuntu 24.04 base pinned by digest; APT packages are not pinned | Varies by package |
| OpenSSL | 3.5.10, official source archive verified by SHA-256 | Apache-2.0 |
| liboqs | 0.16.0, pinned source commit | MIT in general; third-party modules have their own notices |
| oqs-provider | 0.12.0, pinned source commit | MIT |
| liboqs-python | 0.16.0.2, official wheel verified by SHA-256 | MIT |

The build applies a local patch to the binding's loader and installs the
modified wheel without network access. Another local script enables the
X25519-BIKE-L1 TLS group in the provider; OpenSSL configuration activates both
the default and OQS providers. The build checks library versions and an
ML-KEM-768 round trip without network access. This smoke test is not a
replacement for upstream test suites and does not verify TLS negotiation.
The build uses pip to install the binding and then removes it from the runtime
virtual environment; add dependencies in a reproducible build rather than
installing them interactively in the running container.

This is not an exhaustive inventory of third-party licenses. Review and
include the required notices before redistributing the resulting environment.
The Dockerfile frontend is resolved by tag, APT packages are not pinned, and
build arguments can override base and source references; rebuilding therefore
does not guarantee bit-identical results. Record hardware, host environment,
software versions and system load when measuring performance.

This is a research and education environment, not a production configuration.
Do not use real secrets. The included experimental libraries require careful
evaluation before any production use.

## Tests and CI

Run unit tests locally with `python3 -m unittest discover -s tests -v`. Offline
CLI integration tests require the built environment:

```sh
docker run --rm --network none -e PQC_INTEGRATION=1 \
  -v "$PWD:/work:ro" -w /work pqc-framework:local \
  python3 -m unittest discover -s tests -p test_integration.py -v
```

The GitHub Actions workflow runs both unit tests and integration checks. CI
validates functionality and error handling; timings from shared runners are
not performance baselines and are not used for regression thresholds.

CI also publishes an SPDX JSON SBOM of the built runtime image using Syft and
audits the Python distributions actually installed in its virtual environment
with pip-audit. The audit fails on known findings and requires access to its
vulnerability service. It does not scan system packages, the native liboqs
implementation or bundled system wheels for vulnerabilities, and it does not
validate the security of the locally patched binding. An SBOM or a clean audit
is not a security guarantee.

## License

See [LICENSE](LICENSE).

## Citation and data

Use [CITATION.cff](CITATION.cff) to cite the software. Generated results remain
local and are ignored by Git. Before sharing them, follow the review guidance
in [docs/data-publication.md](docs/data-publication.md). Benchmark datasets
owned by the project author use
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); third-party data may
have different terms. The software remains under the MIT license.
