# Preparing benchmark data for publication

This guide describes a manual review process. It does not publish data, create
a DOI, or establish that a dataset is safe to disclose. Results are ignored by
Git and remain local unless explicitly shared.

## Before running

Use only ephemeral test keys and the framework's non-secret test message. Do
not supply sensitive information in algorithm names, output paths, environment
variables or other configuration. Record the experimental procedure, machine
conditions and known limitations; performance does not establish security.

## Review every artifact

1. Inspect the raw `observations.csv`, `metadata.json`, generated `summary.json`
   and HTML report, along with any logs, filenames and supplementary files.
   Reports embed configuration and environment metadata, so reviewing only the
   CSV is insufficient.
2. Look for private keys, shared secrets, credentials, personal information,
   internal paths and infrastructure details. The metadata can include
   environment-supplied source references, a user-supplied output path, CPU
   model, system load, affinity, cgroup values, file paths and file hashes.
   Even non-secret machine details can be sensitive in context.
3. Remove or redact sensitive material in a separate publication copy. Do not
   alter the original run. Review all derived reports after redaction; regenerate
   them from the publication copy so the HTML does not retain the original
   metadata. Document what was redacted and how that limits reproducibility.
4. Check the dataset and every included third-party component for permission to
   redistribute. A pattern-based secret scanner can supplement manual review,
   but neither approach guarantees that all sensitive information is found.
5. The project uses [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
   for benchmark datasets owned by the project author. Confirm ownership,
   attribution and redistribution rights before publication; third-party data
   is not automatically covered and may have different terms. The repository's
   MIT license applies to the software. Do not attach CC BY 4.0 to material
   without authority to license it.
6. Describe the framework revision, configuration, library versions, raw data,
   analysis settings, failed or missing observations, environment and threats to
   validity. Do not claim the measurements generalize to other systems.

## Citation and archival

`CITATION.cff` describes how to cite the software. If a dataset is published
separately, provide its own title, authors, version, license and persistent
identifier, and cite it separately from the software. A future archival deposit
may provide a DOI; add it only after it actually exists. Do not invent a DOI,
release version, publication date or third-party attribution.
