# AetherLab

**Local-first scientific research workstation** — immutable evidence, reproducible reference activities and portable laboratories.

> Development candidate. Native release qualification and individual requirement closure are not yet certified. No external Aether installation is required.

![Actual Chromium artifact explorer showing a synthetic CSV](docs/assets/artifact-explorer.jpg)

AetherLab preserves original source bytes, exact scientific artifact references, protocols, observations, provenance, claims, local reviews and reports. Importing an assertion is not observing execution; verifying hashes is not validating a scientific claim; a repeat is not independent replication.

## Quickstart

Python 3.11 or 3.12, Windows or Ubuntu; CPU only.

```sh
python -m pip install . -c constraints.txt
aetherlab doctor --json
aetherlab --workspace "Research Lab" workspace init
aetherlab --workspace "Research Lab" serve
```

Open the loopback address printed by the server. Create a project or load an editable synthetic example. For offline installation see [wheelhouse instructions](docs/PORTABILITY.md).

## Architecture

```mermaid
flowchart LR
    UI[Local browser] --> S[Shared service]
    CLI[CLI] --> S
    SDK[Python SDK] --> W[Workspace]
    S --> W
    W --> DB[(SQLite metadata and revisions)]
    W --> B[(Content addressed blobs)]
    S --> G[Provenance and catalog]
    S --> R[Explicit reviewed reference worker]
    R --> W
    S --> E[Evidence comparison and claims]
    S --> X[Inert descriptors and exchange]
    E --> P[Pinned reports and bundles]
    P --> B
```

## Scientific reference laboratory

![Computed synthetic calibration y = 1 + 2x](docs/assets/calibration.png)

This plot was produced by Matplotlib from the actual synthetic calibration fixture. The least-squares reference returned intercept 1 and slope 2 within 1e-10. It is not empirical evidence.

- Exact byte imports, typed CSV/Arrow/Parquet previews, finite arrays, inert document inspection.
- Immutable project/protocol revisions, search, collections and typed provenance.
- Six reviewed numerical activities, comparison policies, external run intake and local claim review.
- Static reports, portable archives, backup/restore and 18 editable synthetic examples.
- Explicit local capability discovery; no adapter activation or automatic execution.

## Measured development benchmarks

Ubuntu, Python 3.11.18, four logical CPUs; three fresh workspace repeats, seed 741. Source revision `3f368ce8f4feefa338dce9f0c18e97636bc5de4f`. All 24 semantic checks passed. These are historical development measurements, not measurements on the final candidate.

| Workload | Successful repeats | Median (s) | Range (s) |
|---|---:|---:|---:|
| W1 | 3/3 | 1.502 | 1.468–1.674 |
| W2 | 3/3 | 0.795 | 0.793–0.800 |
| W3 | 3/3 | 0.131 | 0.126–0.135 |
| W4 | 3/3 | 1.518 | 1.493–1.679 |
| W5 | 3/3 | 7.691 | 7.457–7.808 |
| W6 | 3/3 | 2.253 | 2.231–2.302 |
| W7 | 3/3 | 3.226 | 3.152–3.245 |
| W8 | 3/3 | 0.114 | 0.112–0.142 |

[Raw observations](docs/evidence/benchmark-3f368ce.json) · [Benchmark harness](scripts/benchmark.py) · [CI run](https://github.com/SaridakisStamatisChristos/AetherLab/actions/runs/48255637907)

## Documentation

[Master handoff](docs/MASTER_HANDOFF_V1.md) · [Requirement register](docs/REQUIREMENTS.md) · [Architecture](docs/ARCHITECTURE.md) · [Schemas](docs/SCHEMAS.md) · [Security and limits](docs/SECURITY_AND_LIMITS.md) · [Research semantics](docs/RESEARCH_SEMANTICS.md) · [Exchange](docs/EXCHANGE.md) · [Workbench](docs/WORKBENCH.md) · [Examples](examples/README.md) · [Checkpoint](CHECKPOINT.md)

## Scope and rights

MIT-licensed original source and synthetic examples. Dependencies are acquired separately; their licenses remain applicable. See [third-party notices](THIRD_PARTY_NOTICES.md). Browser assets are packaged locally. One local writer, no public server, no OS sandbox, no arbitrary execution, no solver or workflow engine duplication. G–L remain unstarted.
