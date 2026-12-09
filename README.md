# AetherLab

**AetherLab 0.1.0rc1 · Local-first scientific research workstation** — immutable evidence, reproducible reference activities and portable laboratories.

> Previous exact-revision native CI: 71/71 tests on each of four Windows/Ubuntu × Python 3.11/3.12 jobs. 24/24 benchmark checks passed. Formal A–F handoff closure is still blocked by remaining acceptance criteria; see the [qualification report](docs/QUALIFICATION_REPORT.md). No external Aether installation is required.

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

![Actual Chromium provenance map](docs/assets/provenance-map.jpg)

## Scientific reference laboratory

![Computed synthetic calibration y = 1 + 2x](docs/assets/calibration.png)

This plot was produced by Matplotlib from the actual synthetic calibration fixture. The least-squares reference returned intercept 1 and slope 2 within 1e-10. It is not empirical evidence.

- Exact byte imports, typed CSV/Arrow/Parquet previews, finite arrays, inert document inspection.
- Immutable project/protocol revisions, search, collections and typed provenance.
- Six reviewed numerical activities, comparison policies, external run intake and local claim review.
- Static reports, portable archives, backup/restore and 18 editable synthetic examples.
- Explicit local capability discovery; no adapter activation or automatic execution.

## Measured candidate benchmarks

Exact source revision `a0e7bef7745fced7130dc663e5b8b723eb1ec281`. Ubuntu, Python 3.11.18, AMD EPYC 9V45 96-Core Processor, 4 logical CPUs, 15.6 GiB visible RAM. Seed 741; three fresh-workspace repeats per workload; 24/24 semantic checks passed. One native numerical thread; timings are runner-specific, not universal performance guarantees. Peak RSS is cumulative process high-water on Linux; raw observations include disk bytes and measurement exclusions.

| Workload | Successful repeats | Median (s) | Range (s) |
|---|---:|---:|---:|
| W1 | 3/3 | 1.891 | 1.853–1.924 |
| W2 | 3/3 | 0.198 | 0.195–0.202 |
| W3 | 3/3 | 0.119 | 0.118–0.120 |
| W4 | 3/3 | 1.535 | 1.451–1.549 |
| W5 | 3/3 | 6.786 | 6.772–7.791 |
| W6 | 3/3 | 2.219 | 2.192–2.283 |
| W7 | 3/3 | 3.266 | 3.224–3.277 |
| W8 | 3/3 | 0.114 | 0.113–0.114 |

[Raw observations](docs/evidence/benchmark-a0e7bef.json) · [Benchmark harness](scripts/benchmark.py) · [CI run](https://github.com/SaridakisStamatisChristos/AetherLab/actions/runs/48263444536)

## Documentation

[Master handoff](docs/MASTER_HANDOFF_V1.md) · [Requirement register](docs/REQUIREMENTS.md) · [Architecture](docs/ARCHITECTURE.md) · [Schemas](docs/SCHEMAS.md) · [Security and limits](docs/SECURITY_AND_LIMITS.md) · [Research semantics](docs/RESEARCH_SEMANTICS.md) · [Exchange](docs/EXCHANGE.md) · [Workbench](docs/WORKBENCH.md) · [Examples](examples/README.md) · [Checkpoint](CHECKPOINT.md)

## Scope and rights

MIT-licensed original source and synthetic examples. Dependencies are acquired separately; their licenses remain applicable. See [third-party notices](THIRD_PARTY_NOTICES.md). Browser assets are packaged locally. One local writer, no public server, no OS sandbox, no arbitrary execution, no solver or workflow engine duplication. G–L remain unstarted.
