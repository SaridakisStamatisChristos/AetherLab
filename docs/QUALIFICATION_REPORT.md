# AetherLab A–F qualification — 2026-12-09

**Native test matrix PASS; formal handoff closure BLOCKED.** Candidate `a0e7bef7745fced7130dc663e5b8b723eb1ec281`. 71 distinct tests ran on each of four native environments (284 executions, 0 failures, 0 skips). The scoped job ran 70 tests with the browser test explicitly skipped there; native qualification exercised it in every environment. 18 gallery cases and 24 benchmark semantic checks passed. These counts do not equal 30 verified packages.

## Exact execution evidence

| Environment | Result | Wheel SHA-256 |
|---|---|---|
| Windows Python 3.11 | 71 passed | `8047f7fa2eab116a989d5e063f1a2c2508850793b09e575e63f999d2ad52e197` |
| Ubuntu Python 3.11 | 71 passed | `242eb881644375cbe5b97b3f52b61c0c90c90b5beffbe7f53cc6ca527ed6de1f` |
| Windows Python 3.12 | 71 passed | `e8550c674146b8895c4303952ef5f3b898fc90c8116df52fc00324ced7cd29cd` |
| Ubuntu Python 3.12 | 71 passed | `bb0417fc9dafab02ecc18effff0eb554c86a773d96bf195add614dee66470cde` |

[Native run 48263444478](https://github.com/SaridakisStamatisChristos/AetherLab/actions/runs/48263444478); [scoped/benchmark run 48263444536](https://github.com/SaridakisStamatisChristos/AetherLab/actions/runs/48263444536). [Raw native qualification records](evidence/F5-FINAL.json) include actual dependency versions, wheel digests, installed paths, doctor output, license metadata, offline guard and parity. CI job artifacts remain subject to GitHub retention. No claim is made that this documentation-only descendant was separately built. The clean wheel tests were on the frozen code candidate above. The final evidence commit must change only documentation/assets, not source/test/workflow/package configuration; compare it to the candidate before relying on equivalence.

## Observed performance

AMD EPYC 9V45 96-Core Processor, 4 logical CPUs, 16366632 KiB visible RAM, Python 3.11.18; seed 741, three repeats, fresh workspaces. perf_counter seconds; fresh workspace per repeat; peak process RSS (Linux high-water, cumulative), setup excluded where indicated; no cache flush; semantic assertions before and/or after measured operation.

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

[Raw benchmark observations](evidence/benchmark-a0e7bef.json) and [actual assets](evidence/ASSETS.md). No inference of universal speed or independent scientific replication.

## Defects repaired and limitations

Earlier failed native qualification exposed Windows Unicode output handling, overly broad browser locator, SQLite concurrent writer race and Windows short/long path alias verification; all repaired and requalified. Earlier records F5-001/002/003 remain in evidence. Native workers use one concurrent process, one native numerical thread, 60s timeout. Offline guard is a Python-level guard plus browser interception, not an OS sandbox. MIT applies to original code and synthetic examples; third-party metadata inventory is not a legal compatibility finding. Initial version registry is v1 only. FTS5 temporary search index is ephemeral, with authoritative fallback.

## Formal gate decision

[All 60 rows](REQUIREMENTS.md) are adjudicated: A1 VERIFIED; 28 A–F packages IMPLEMENTED_UNVERIFIED; F5 BLOCKED; all 30 G–L packages OPEN. Individual residual work is stated in the register. Green CI does not waive contractual criteria. Particularly material incomplete items are adversarial resource/migration/restart coverage, full typed format and independent oracle cases, complete UI review/recovery workflows and comprehensive parity. No user-accepted deviations. No G–L implementation, merge to main, release tag or publication. Continue from this exact code candidate and close remaining anchor criteria in dependency order; then rerun the complete native matrix on the repaired exact revision.
