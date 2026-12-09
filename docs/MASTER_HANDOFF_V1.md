# AetherLab — Master Implementation Handoff v1.0

**Wave IV / 06 of 06 · Engineering & Research Infrastructure · 2026-12-07**  
**Proposed target:** https://github.com/SaridakisStamatisChristos/AetherLab  
**Predecessor:** AetherWorkflow. **Successor:** none within Wave IV.  
**Authority:** Developer specification only. Inspect the actual repository, instructions, dependencies and branch history before mutation. No implementation or successful qualification is implied.  
**Initial release:** A–F, 30 mandatory packages. **Advanced:** G–L, 30 packages. All 60 initially OPEN.

## 1. Product decision

Build an independently usable, local-first scientific research workspace. AetherLab owns the organization, discovery, relationships, provenance, portability, review and presentation of research. It is not a second solver, notebook kernel, experiment scheduler, distributed computation platform or workflow compiler. Its primary object is a research project with a versioned question, hypotheses, protocols, resources, observations, computational activities, derived artifacts, claims, limitations and reports. The initial release is useful with zero other Aether installations: local artifact ingestion, native previews and descriptive summaries, structured research records, exact version linking, integrity verification, search, reproducibility assessment, project comparison and evidence bundles work entirely on their own.

The initial integration surface is **inert exchange and explicit local discovery**, not unrestricted process launching. An installed capability may be registered through a user-selected declarative descriptor and queried as a catalog entry without executing it. AetherLab supplies a fixed, reviewed built-in reference activity registry for meaningful standalone demonstrations. Existing Aether tools may produce or consume neutral files voluntarily. Do not invent compatibility with a format that has not been inspected. Adapters for live execution, cross-workstation plans, notebook kernels, and distributed resources belong to G–L. No other Aether repository may be modified in this handoff. No mandatory external ecosystem dependency.

### 1.1 Responsibility boundaries

| Component | Owns | AetherLab interaction |
|---|---|---|
| AetherData | Typed data transformation and validation | Catalog immutable dataset versions; import/export neutral tabular files |
| AetherMesh | Mesh generation and engineering | Catalog mesh metadata and opaque verified content; advanced adapter may preview supported topology |
| AetherExperiment | Trial designs, replication and inference | Track trial manifests and observed results; never count repeated imports as independent trials |
| AetherNotebook | Editable notebooks and local kernels | Inert notebook inspection; advanced explicit launch/reproduction, never automatic execution |
| AetherWorkflow | Typed DAG compilation and execution | Catalog workflow and run manifests; advanced plan delegation to its own engine |
| AetherGrid | Distributed compute | Optional advanced adapter; no new cluster scheduler |
| Scientific workstations | Scientific equations and solvers | Import outputs with exact source and units; do not reimplement their domains |
| AetherLab | Projects, artifact identity, research records, claims, evidence and review | Standalone system of record with optional integration |

### 1.2 User journey

1. Create a research project from a blank template or an editable synthetic example. State the question, protocol, planned measurements, assumptions, acceptable tolerances and limitations. Freeze a protocol revision before collecting evidence if the researcher wishes to distinguish confirmatory from exploratory work; later edits create a new revision, not retrospective alterations.
2. Import local files explicitly. Inspect original hashes, types, previews, sizes, declared units and source attribution. Record exact artifact versions. Attach notebook, workflow or experiment manifests as inert research resources; unsupported content remains opaque, downloadable and visibly unverified.
3. Organize activities, observations, notes and claims. Connect a claim to exact evidence, contextual assumptions and contrary results; record user interpretation separately from measured values. Use search and the provenance graph to inspect upstream inputs, downstream dependents and stale links. A failed or missing result remains visible.
4. Execute a reviewed built-in reference activity or import an externally produced run. Inspect its actual inputs, method version, environment, seed if relevant, warnings and results. Compare a repeat against explicit comparators. Never classify two matching files alone as independent scientific replication.
5. Assemble a report from pinned research records and artifacts, then export a portable evidence bundle. Verify offline without executing content. Import into a new workspace, verify exact identity, inspect provenance and optionally rerun only admitted built-in activities after explicit approval. Edit the new project without silently changing the archived original.

### 1.3 Release envelope and non-goals

- Python 3.11/3.12 x86-64, native Windows and Ubuntu, CPU only, offline following dependency acquisition. Installable wheel, SDK, CLI, editable project JSON, local browser UI, no mandatory Node runtime or cloud account. No background telemetry or automatic package installs.
- A–F: one local user, one writer service per workspace, bounded file imports, safe content inspection, typed research records, reference activities, report assembly, export/verification, backup/restore. Local browser bound to loopback; no public network binding by default. Local application controls are not OS-level security isolation.
- A–F exclude automatic arbitrary Python, shell, SQL, external executable launch, remote fetch, plugin installation, distributed workers, simultaneous multi-user editing, AI-authored citations or automated truth judgments. Imported scripts and executable documents are inert. Native installers and optional external adapters are advanced.
- Proposed configurable downward limits: 50 projects per workspace, 10,000 catalog records per project, 25,000 lineage edges, 10,000 revisions per project, 64 MiB per artifact, 2 GiB workspace quota, 2 MiB metadata JSON, 100,000 tabular rows and 128 columns in admitted previews/activities, 1,000,000 array elements, 8 MiB decoded preview budget, 16 megapixels per raster, 1,000 ZIP entries and 512 MiB total expanded import, 100:1 maximum expansion ratio with explicit accounting, 50 report sections, two reference workers maximum, 60 s reference activity wall-time. Preflight bounded arithmetic and stream size checks. Reject safely, don't truncate unless explicitly requesting a preview with a visible truncation notice. Limits are design defaults, not measured capacity.

## 2. Technology and rights

Recommended `src/` layout; Python stdlib `sqlite3`, `hashlib`, `pathlib`, `zipfile`, `json`, `dataclasses` where appropriate; Pydantic for strict versioned objects; NumPy and SciPy for modest admitted reference activities; PyArrow for typed table/Parquet interoperability; Pillow for bounded raster decoding; Matplotlib for static scientific plots. Use locally packaged graph visualization (Cytoscape.js or justified equivalent) and a small mature local HTTP stack or standard HTTP server with carefully defined request limits. SQLite relational constraints and transactions are the workspace authority; search uses FTS5 when available with a bounded deterministic fallback and identical defined query semantics. Do not make a system-specific extension a hard requirement without native verification. Store actual scientific results in neutral immutable artifacts; use SQLite for metadata, indexes and relationships rather than loading large BLOBs into queries. Separate raw source files from generated previews. No heavyweight orchestration framework or service mesh.

Prefer MIT for original source subject to rights. Qualify actual versions, direct constraints and resolved dependency inventories on both platforms. Preserve third-party license notices, bundled browser assets and synthetic fixture authorship. Do not imply that installing dependencies constitutes authorization to redistribute their binaries. All shipped examples are synthetic or explicitly redistributable. Do not include private datasets in fixtures, screenshots, telemetry or CI. Offline operation does not mean dependencies can be acquired without any connectivity; provide documented wheelhouse installation. Library choices are proposed architecture decisions, not observed compatibility claims.

## 3. Architecture

```mermaid
flowchart LR
    UI[Local research workspace] --> S[Shared application service]
    CLI[CLI and Python SDK] --> S
    S --> P[Project and protocol revisions]
    S --> I[Inert import and validation]
    I --> A[Content-addressed artifact store]
    P --> D[SQLite catalog and evidence ledger]
    A --> D
    S --> Q[Search and provenance graph]
    D --> Q
    S --> R[Reviewed reference activities]
    R --> A
    R --> D
    S --> C[Capability catalog and neutral exchange]
    D --> E[Evidence comparison and report builder]
    A --> E
    E --> B[Portable bundle and verification]
    C -. Advanced approved adapters .-> X[Independently installed workstations]
```

Recommended modules: `contracts`, `canonical`, `workspace`, `revisions`, `artifacts`, `catalog`, `metadata`, `importers`, `previews`, `search`, `provenance`, `protocols`, `observations`, `claims`, `activities`, `comparison`, `capabilities`, `exchange`, `reports`, `bundles`, `recovery`, `gallery`, `cli`, `workbench`. Advanced adapters live outside mandatory core. One application service is called by SDK, CLI and browser. The browser never performs authoritative scientific computations, determines trust or constructs canonical records by itself.

### 3.1 Core objects and identity

Strict schema-versioned `Workspace`, `Project`, `ProjectRevision`, `ProtocolRevision`, `ArtifactRef`, `ArtifactVersion`, `ImportReceipt`, `ActivitySpec`, `ActivityRun`, `Observation`, `Claim`, `EvidenceLink`, `ProvenanceEdge`, `CapabilityDescriptor`, `ComparisonRecord`, `ReportRevision`, `BundleManifest`, `IntegrityFinding`, `AuditEvent`. Separate stable IDs from display names and exact revision IDs. IDs use a bounded ASCII alphabet; Unicode titles and content preserve original codepoints, no silent normalization. Renaming a project must not rewrite provenance. Raw byte digest H = SHA256(raw); semantic reference S = SHA256(canonical({format, schema_version, raw_digest, metadata_digest})). Two identical byte blobs with different units or declared schema are not automatically the same scientific artifact. Deduplicate physical blobs only; retain distinct receipts, sources, attribution and version references. Do not deduplicate observations by numerical equality. Use explicit observation identities and relationships.

Canonical JSON rejects duplicate object keys, nonfinite floats, bool-as-int, unsupported schema versions, excessively deep objects and unknown semantic fields; preserve declared numeric types and signed zero policy. Do not send >53-bit integers to JS as ordinary numeric values; use tagged exact decimal/integer representations. Binary artifact headers and metadata must be preflighted. Schema migration must be explicit, tested, reversible by preserving original bytes, and never silently lose fields. Missing values are distinct from zero, empty string and invalid measurement. Unknown units are not dimensionless; only exact compatible declared conventions may compare in A–F, with any unit conversion advanced or explicitly implemented by a reviewed operation. Never infer units or time bases from column labels alone.

### 3.2 Persistence, ownership and recovery

Use one workspace owner, exclusive writer lock with documented Windows/POSIX behavior, SQLite foreign keys enabled, explicit transactions on both Python versions, tested busy handling. Readers may use read snapshots; avoid unsafe assumptions about WAL availability on network filesystems. Support local filesystem only in A–F. Project mutation is optimistic: caller supplies expected revision, stale edits return a conflict, not a last-writer-wins silent overwrite. Keep immutable old revisions. Stage a bounded artifact to a temp file inside same filesystem; flush and hash, atomically rename, verify digest/size, then transactionally publish catalog reference. A crash before DB commit may leave unreferenced blobs; never publish metadata referencing missing content. Recover by checking reachable refs, stale staging, and database integrity. Filesystem/DB durability guarantees are scoped to observed process crash tests; no blanket power-loss or storage-device certification. Orphan cleanup is dry-run by default, explicit confirmation, protects pinned versions, report and bundle roots, and current import staging. Backup via SQLite consistent snapshot plus reachable blob manifest under writer ownership; verify before restore to new directory; never overwrite active workspace automatically.

### 3.3 Research semantics and provenance

Provenance has typed entities, activities and agents/attribution. Directed dependency edges point input entity -> activity -> output entity. Inputs and outputs are exact versions; activities never mutate inputs. Derivation subgraph must be acyclic; other relationships (related-to, cites, contradicts, same-study) are separate and may be cyclic. An externally claimed lineage edge records its source and verification state; do not convert it to observed execution evidence. A native run has immutable activity version, parameters, input refs, timestamps, environment, seed if applicable, status, outputs and diagnostics. Importing the same external run twice creates receipts, not two independent runs. Imported external run IDs are scoped by origin namespace; collisions with differing manifests cause conflict. Distinguish planned, observed, imported-unverified, verified-integrity, reproduced-within-tolerance and user-interpreted claims. Integrity proves bytes match a manifest, not scientific truth, independent provenance or author identity.

Claims are editable user-authored statements with exact revision, evidence links typed supports/contradicts/context/limitation, protocol link, scope and status (draft, under review, reviewed, superseded, withdrawn). A review is an attributable local user record, not external peer review. Never automatically upgrade claim status from p-values, matching hashes or a successful computation. Mark a current claim stale if a pinned evidence ref is missing/corrupt, a relevant source revision superseded under its explicitly selected freshness policy, or review target differs. Preserve historically pinned claims and their old versions; do not rewrite history. A newer dataset does not invalidate a historical claim automatically; distinguish "historical pinned" from "current follow-head". A report contains exact pinned refs and a rendered snapshot; dynamic views may warn about newer versions but never change archived bytes.

### 3.4 Reproducibility and comparison

Use explicit result states `not_attempted`, `blocked`, `running`, `completed`, `failed`, `cancelled`, `interrupted`, `invalid`, `integrity_error`, `unsupported`. Comparison is separate: `exact_bytes`, `semantic_match`, `within_tolerance`, `mismatch`, `incomparable`, `missing`, `not_attempted`. Byte equality is appropriate for identical binary copies; canonical semantic match for same schema/values; numerical tolerance for matching finite shapes, axes, units, missingness and metric definitions. For each value compare |a-b| <= atol + rtol*|b| with reference b and nonnegative finite tolerances; exact integers and IDs remain exact. Avoid overflow from subtraction or threshold multiplication with stable scaling or explicitly reject unrepresentable ranges. Document asymmetry, signed-zero policy, null masks and nonfinite classifications; no silently dropping values. Report max absolute and relative discrepancy with denominator convention and failing indices. No "reproduced" if only file integrity checked. Distinguish rerun in same environment, rerun with changed environment, independent method and independent data. Reruns of stochastic reference activities require same seed and algorithm/version for repeatability; independent streams require explicit seeds and logical trial identity. Do not promise universal cross-platform bitwise equality. Evidence can be externally imported, not necessarily independently verified by AetherLab.

### 3.5 Local capability discovery and trust boundary

A capability descriptor is inert bounded JSON: namespace/id, declared version, supported artifact kinds, input/output schema IDs, documentation path or inert URL text, descriptor digest, provenance, discovery timestamp and state. No executable path, shell text, import name or environment expansion is interpreted by A–F. User selects a descriptor file or an explicitly configured local directory; no arbitrary recursive disk crawl, registry probing or network discovery. Duplicate descriptors with same ID/version/digest coalesce catalog presentation while retaining receipts; conflicting digests are shown as conflicts. Missing descriptor becomes unavailable, historical references remain. Distinguish `declared`, `present`, `compatible_exchange`, `verified_adapter`, `unavailable`, `conflict`; A–F cannot claim verified_adapter. Match neutral schemas only on actual supported versions and metadata, not on branding. Externally imported notebook/workflow content may contain code or commands; inspect as text/metadata, no execution. URL strings remain inert, no automatic browser fetch. Advanced trusted adapter registration is an explicit user action outside project content.

### 3.6 Safe browser and data handling

Loopback server binds 127.0.0.1, random per-session token and strict origin/Host validation, CSRF-resistant mutation endpoints, size/time/rate bounds, CSP no remote assets, escaping for all user strings. No unsafe HTML rendering, no SVG script execution, no imported JS or notebook rich output trust. Raster images decoded with dimensions/byte limits; SVG treated as inert text or rendered through a separately qualified sanitizer, never directly injected. Text preview uses escaped text, binary/unknown types show metadata only. File import by explicit user upload or CLI path; browser must not browse unrestricted filesystem. Prevent path traversal, absolute paths, drive names, symlinks, device files, Windows reserved names, case-insensitive collisions, ZIP duplicate entries and decompression bombs. Verify actual hashes during bounded streaming before publishing. Report HTML self-contained, no scripts required for static viewing, no remote fonts or URLs fetched. CSV exports warn about formula interpretation and provide a separately labeled spreadsheet-safe view if implemented; canonical data never silently modified.

### 3.7 SDK and CLI contract (proposed)

```python
from aetherlab import Workspace, ArtifactRef, ComparisonPolicy
with Workspace.open("research-lab") as lab:
    project = lab.create_project(title="Diffusion study")
    artifact = lab.import_file(project.id, "observations.csv", schema="table/v1")
    rev = lab.save_protocol(project.id, expected_revision=project.revision,
                            question="Does the reference model fit the observations?")
    result = lab.verify_artifact(artifact.ref)
    assert result.integrity == "verified"
```

API names may be refined before freeze, but publish executable examples and parity checks. CLI proposed: `doctor`, `workspace init`, `project new/list/show`, `import`, `artifact inspect/verify`, `search`, `protocol save`, `claim add/review`, `activity list/run`, `compare`, `capability register/list`, `report build`, `bundle export/verify/import`, `backup`, `restore`, `serve`. Every command provides `--json` where meaningful, clear exit codes (0 successful operation; nonzero validation, missing data, integrity failure, unsupported or failed execution; a scientifically negative result is not necessarily a command failure), actionable error locations and offline diagnostics. Keep stdout machine-readable and logs stderr. No CLI command silently authorizes execution on import. Provide doctor output of actual optional capabilities and limits, not marketing claims.

## 4. Initial release — campaigns A–F

Each package has implementation, tests, documentation and an exact-revision evidence requirement. All packages are OPEN until actual observations satisfy acceptance criteria. Dependencies below are direct release prerequisites; do not treat test-only scaffolding as functional completion.

### Campaign A — Research foundation and workspace integrity

#### A1 — Installable application and capability baseline
**Depends on:** none.  
**Deliver:** package, constrained dependencies, `doctor`, config schema, workspace bootstrap and explicit offline acquisition instructions. Implement an actual SDK import, CLI entry point and local resource paths based on installed package resources, not repository current directory. Record platform, dependency versions, supported schemas, FTS availability, worker limits and optional capabilities. Initialize an empty workspace and reopen it without network or any Aether dependency. Include a diagnostic reference activity which produces a typed finite scalar and a manifest rather than a pretend scientific claim.

**Acceptance:** clean source and wheel installs; `doctor` and `workspace init` work outside source tree; no network on startup; unavailable optional components reported accurately; verify native path names containing spaces and Unicode. Test unsupported Python and invalid config with actionable refusal. Include dependency inventory and preliminary license notices. F5 repeats on full matrix.

#### A2 — Strict research object schemas and canonical identity
**Depends on:** A1.  
**Deliver:** implement all core identity types in §3.1 with strict validation and migration registry. Explicitly represent content digest, semantic digest, units/quantity kind, format, declared schema, missingness, origin namespace, timestamps and verification state. Canonical serialization is centralized and versioned. Distinguish references to mutable project heads from exact immutable revisions; reject ambiguous links where exact versions are required. No arbitrary executable fields accepted as configuration.

**Acceptance:** golden canonical fixtures on both Python versions, duplicate-key rejection, invalid digest/ID rejection, bool vs number, signed-zero and exact-integer roundtrip, metadata-order invariance, unit-change identity difference, unknown schema refusal. Unknown optional presentation metadata may roundtrip under a bounded designated extension field; unknown semantic fields fail. Independent hashlib reference verifies raw digest and canonical fixture bytes.

#### A3 — Transactional workspace, project history and recovery
**Depends on:** A2.  
**Deliver:** SQLite metadata schema with foreign keys, explicit transactions, migration versions, immutable revisions and optimistic expected-head checks. Writer lock lifecycle and read snapshots; record local audit events for actual mutations. Project archive/unarchive preserves identity; destructive operations are not ordinary editing. Crash recovery detects interrupted transactions/staging, validates catalog references and provides an explicit repair diagnostic instead of recreating lost data. Workspaces open read-only when the writer is unavailable or report clear refusal.

**Acceptance:** stale writer conflict with two clients, atomic revision save, simultaneous lock acquisition, rollback on injected exception, subprocess termination before/after commit, interrupted upgrade refusal, restore original revision. No lost completed state and no duplicate logical revision. Windows and Ubuntu lock/reopen tests. Record exact durability boundaries and unsupported network-filesystem behavior.

#### A4 — Content-addressed artifact store and bounded imports
**Depends on:** A2,A3.  
**Deliver:** streaming raw SHA-256, staged same-filesystem publish, semantic artifact refs, source receipts and independent provenance for deduplicated bytes. Implement safe bounded local-file intake and explicit upload streams; never accept project-supplied absolute paths or automatically follow symlinks. Quota accounts for unique physical blobs and metadata; preflight plus actual byte counting prevents race/underestimate. Integrity scanner checks referenced files, wrong bytes and missing blobs. Dry-run orphan inventory; garbage collection requires explicit approval and protects all revision/report roots.

**Acceptance:** import identical bytes with two source receipts and changed units; one physical blob, separate semantic refs where necessary; injected crash before catalog commit produces only an orphan; corruption and missing references surfaced; failed upload leaves no published record. Reject over-limit input, symlink escape, drive/path traversal, case collision and malicious filenames. Test concurrent duplicate import under single writer. Golden hash verified with independent standard library call.

#### A5 — Shared service, SDK and CLI foundation
**Depends on:** A1,A2,A3,A4.  
**Deliver:** one application service implements project CRUD, protocol draft/freeze, artifact import/inspect/verify and catalog read paths. SDK and CLI invoke the same contracts; JSON diagnostics include record ID, field path and stable error category. Add executable starter fixture with project metadata, raw data, protocol and one reference diagnostic. Document installation, first run, exit codes, revision conflicts and file ownership. Do not defer core functions to browser handlers.

**Acceptance:** independent SDK/CLI same-input parity for canonical records excluding deliberately nondeterministic receipt IDs/timestamps; CLI handles Unicode file paths and missing/malformed files; `--json` stdout parses cleanly; diagnostic actually executes offline and output is inspectable. Test no ecosystem import or external command. Record executable commands and outputs.

### Campaign B — Scientific artifact catalog and discovery

#### B1 — Typed tabular intake and native previews
**Depends on:** A5.  
**Deliver:** CSV with user-declared dialect, encoding, column types, decimal and missingness rules; Arrow IPC/Parquet for admitted bounded primitive schemas. Preserve exact original bytes; create normalized artifacts only through an explicit import activity and lineage. Preview rows with exact typed cells, null mask, row IDs and visible row count/truncation; metadata distinguishes source declarations from inferred statistics. Reject ambiguous duplicate columns, invalid casts, unsupported nested/object types and invalid UTF-8 rather than guessing. Allow opaque registration of unsupported formats separately.

**Acceptance:** BOM CSV, quoted delimiter/newline, null vs empty string, exact int64 beyond 2^53, decimal roundtrip, non-ASCII column values, explicit parse errors with row/column, malformed Parquet and oversized metadata preflight. Compare Arrow normalized data with independent csv reader for admitted fixture. Export and reimport preserves exact selected semantics; source bytes digest unchanged.

#### B2 — Document, array and media catalog
**Depends on:** A4,A5.  
**Deliver:** bounded plain text/Markdown, inert JSON, `.ipynb` metadata and cell source inspection, recognized workflow/run manifests, finite rank-1/2 numeric arrays using safe `allow_pickle=False`, raster previews with decoded pixel limits. Unknown scientific formats register as opaque content with user metadata and original downloadable bytes. Render no untrusted HTML, notebook output JS, SVG or PDF active content; PDF is opaque or safe text extraction only if separately qualified. No content-triggered subprocess. Record format recognition vs verified schema explicitly.

**Acceptance:** inspect notebook containing side-effect code without executing it; malicious HTML displays as literal text; unrecognized schema remains opaque and cannot become runnable. Test malicious NumPy object arrays, shape overflow, image decompression bomb, oversized text and invalid JSON duplicate keys. Preserve exact raw bytes and metadata for each opaque asset. No network request during preview.

#### B3 — Scientific metadata, tags and collections
**Depends on:** B1,B2.  
**Deliver:** editable metadata revisions for title, description, authorship, source, licensing, dataset units, variable definitions, time basis, method version, citations as user-supplied identifiers, tags and project collections. Curated collection membership references exact versions or explicitly follows a head, with visible mode. Editing metadata produces a new semantic version while reusing underlying blob; historical evidence is unchanged. Record source claims separately from observed facts and license unknown distinctly from permission granted.

**Acceptance:** rename and retag without identity loss; metadata revision creates expected semantic digest and retains original; pinned collection unaffected by new revision; follow-head visibly updates; invalid unit/axis conventions rejected where supported; absent license not misrepresented. Test duplicate tags, ordering and controlled vocabulary normalization without modifying original text.

#### B4 — Bounded search, facets and catalog navigation
**Depends on:** B3.  
**Deliver:** project-scoped exact ID/hash search, text-token search over approved indexed metadata and bounded text previews, facets for kind/tag/status/license/date, stable cursor pagination and deterministic sorting. Define token normalization and matching rules independent of index implementation; use FTS accelerator only where parity established, otherwise bounded fallback. SQL queries parameterized, FTS query syntax escaped/compiled from restricted tokens. Do not index private file paths or raw full datasets without explicit selection. Show index freshness and rebuild atomically from authority records.

**Acceptance:** independent brute-force oracle for generated catalog including Unicode, duplicate titles, empty queries, punctuation, hostile query strings and pagination ties; no skipped/duplicated rows under fixed snapshot; record index rebuild and stale-index detection. Compare FTS and fallback result sets (ranking may differ only if separately documented). Bounded search time and pagination over 10,000 synthetic records without loading blobs.

#### B5 — Provenance graph and artifact version navigation
**Depends on:** A3,B3,B4.  
**Deliver:** typed entity/activity/attribution records; derivation edges with exact immutable refs and source state; graph validation and transitive upstream/downstream query; separate cyclic citation and annotation relationships. Prevent derived output -> its own ancestor cycle, duplicate ambiguous references and dangling links except explicit unresolved external placeholder records. Compute deterministic lineage slice for report/export targets; show unresolved external nodes and imported declarations distinctly. Avoid exponential path enumeration; adjacency traversal O(V+E), bounded node/edge budgets.

**Acceptance:** chain, fan-out, diamond, independent branches, repeated import, dangling external placeholder and malicious cycle fixtures. Compare reachable node set against independent BFS; graph direction and edge labels correct; pinned old version retains its edges; related-to cycle allowed while derivation cycle rejected. Test large bounded graph and truncation warning without pretending omitted nodes absent.

### Campaign C — Research protocols, activities and reproducibility

#### C1 — Research questions, protocols and observation records
**Depends on:** A5,B3,B5.  
**Deliver:** structured question, hypothesis, method, planned outcome/metric, inclusion/exclusion, expected units, acceptance tolerances, randomization/seed policy, scope and limitations. Protocol draft/freeze/supersede lifecycle; actual observations link exact protocol revision and source activity, acquisition method and logical unit ID. Deviations are new attributable records, not silent edits; observations without frozen protocol marked exploratory/not preregistered. Preserve negative results, missing values and failed attempts.

**Acceptance:** frozen protocol cannot mutate; new revision retains old observations; observation duplicate ID conflict, same value different logical units accepted; deviations visible; missing reason required when declared; outcome units and comparator validated. A post-hoc protocol does not become preregistered by editing timestamps; local timestamps are not external notarization.

#### C2 — Reviewed reference activity registry and execution
**Depends on:** C1,B1,B2.  
**Deliver:** versioned fixed registry of bounded operations: descriptive finite-array/table summary, explicit column selection and missing-count summary, linear least-squares reference fit with rank check, deterministic trapezoid integration, seeded normal-sample diagnostic and comparison residuals. Use mature numerical libraries and document exact conventions. No operation chosen by arbitrary module or shell name. Worker uses fixed entry point, immutable input refs and bounded settings. Controller owns ledger, validates staged outputs, publishes result/status atomically. Distinguish reference activity from complete scientific workstation. Each operation has parameters, inputs, outputs, algorithm version, resource limit and diagnostics.

**Acceptance:** hand fixtures in §6, independent least-squares oracle, constant and rank-deficient cases, invalid data rejection, numerical overflow refusal, seed repeat across worker schedules, and missing-data policy. Every declared operation executable via SDK/CLI and UI, not just a schema. Worker crash/timeout/cancel yields explicit terminal state and no false output; no unreviewed code execution. Bound thread/worker counts and verify process cleanup where supported.

#### C3 — External evidence intake and run identity
**Depends on:** B5,C1,C2.  
**Deliver:** neutral `research-run/v1` manifest schema: origin namespace, run ID, activity ID/version, parameters, inputs, outputs, environment, seed, status, warnings, timestamps, exact artifact refs and declared lineage. Separate imported assertions from native observations. Accept inert known-format manifests only through schema validation; unknown formats stay opaque. Repeated same manifest creates receipt not run/replicate. Same scoped identity with different content produces conflict and no overwrite. Validate artifact hashes if supplied; incomplete evidence records missing refs without marking success locally. Import failure records remain visible.

**Acceptance:** import manifest twice and verify one logical run/two receipts; same ID different namespace distinct; same namespace conflicting bytes refused; incomplete bundle shows missing artifact; external `completed` never changes local verification into executed; failed external run retained. Test neutral exporter roundtrip and exact original bytes. No other Aether repository required; no invented format compatibility.

#### C4 — Evidence verification, numerical comparison and rerun
**Depends on:** C2,C3.  
**Deliver:** explicit verification of all reachable artifact bytes, schema and declared scientific metadata; independent status for manifest integrity and scientific reproduction. Compare exact bytes, canonical typed values or finite numerical arrays with explicit atol/rtol and matching axes/units/masks/metric definition. Record policy, exact refs, discrepancies and failure indices. Explicit rerun of an admitted reference activity uses frozen inputs/settings/seed and fresh attempt identity. Compare resulting content and record environment changes; external activity cannot rerun without adapter and reports unsupported. Never conflate repeat with replication.

**Acceptance:** exact, within/outside tolerance, shape/axis/unit/mask mismatch, signed-zero policy, extreme values and missing source; independently compute discrepancy fixture; corrupt blob prevents rerun. Rerun deterministic and seeded operation, mismatch fixture preserved, different seed not silently equal to original. Verify imported run remains unexecuted after verification. Distinct outcomes visible in API and UI.

#### C5 — Claims, evidence links and research review
**Depends on:** C1,C3,C4.  
**Deliver:** versioned claims, supports/contradicts/context/limitation links, local reviewer identity labels, review notes and status transitions; evidence completeness and freshness diagnostics. Require exact target revision in review; edits create new draft version and preserve historical reviews. Review queue groups missing/corrupt, unverified, superseded follow-head and unsupported rerun findings without inferring truth. Link protocol deviations and negative results. Allow claim withdrawal without deleting evidence.

**Acceptance:** contradictory evidence stays displayed; old claim remains pinned when dataset new version created; follow-head claim warns on change; corrupt evidence marks current review stale without rewriting old status; stale review cannot approve changed revision. No automated claim truth or peer-review certification. Roundtrip links and reviews through neutral bundle, and test that successful rerun does not change claim status automatically.

### Campaign D — Research exchange, reports and portable archives

#### D1 — Inert capability catalog and compatibility matrix
**Depends on:** A5,B4,C3.  
**Deliver:** declarative descriptors and user-scoped discovery from selected files/folder, bounded and nonrecursive unless explicitly specified. Index available/declared/unavailable/conflict states and supported neutral schemas. Compatibility compares versions and exact schema declarations plus actual AetherLab import support; no execute/launch semantics. Display source descriptor hash, timestamps and declared versus verified capabilities. Include synthetic descriptors for diverse scientific domains, labeled examples rather than actual installed Aether products.

**Acceptance:** duplicate descriptor receipts, changed descriptor conflict, removal/unavailable state, incompatible schema, malformed hostile path/URL fields, bounded discovery. Test no subprocess/network invocation while discovery or clicking inert catalog entry. Registry is useful with zero descriptors and shows no false installations. Actual format adapter only after inspected contract and tests.

#### D2 — Neutral artifact and research exchange contracts
**Depends on:** B1,B2,C3,D1.  
**Deliver:** documented versioned `artifact-ref/v1`, `research-run/v1`, `project-exchange/v1` and supported tabular/scalar/array encodings. Export manifests, metadata, units, observations, protocol refs and source hashes; explicitly describe missing/unavailable refs. Inert import of exchange packet preserves origin namespace and creates new workspace-local IDs with mapping rather than global overwrite. Provide standalone schema examples and consumer fixture using standard tools without importing AetherLab. Do not require external tools or name an adapter without verifying its actual contract.

**Acceptance:** exchange between clean independent workspaces, exact raw file and semantic ref parity, stable ID mapping, metadata and source lineage retention, conflict and unsupported version refusal. Independent JSON/Arrow consumer reads sample. Unsupported types remain opaque. Export with missing artifact gives clear incomplete status, not falsely portable claim.

#### D3 — Pinned scientific reports and reference rendering
**Depends on:** C4,C5,D2.  
**Deliver:** structured report sections (question, methods, evidence, figure, table, claim, limitations, bibliography/user citation list), exact refs and author notes. Generate static self-contained HTML and Markdown with artifact links/files and bounded inline raster images; include units, warnings, comparator, failure statuses and verified vs imported labels. Report revision stores exact source refs and rendered bytes, reproducible content under declared stable rendering conditions. No arbitrary templating execution, HTML injection, invented citations or automatic claims. Static plot from admitted typed series, actual numeric values, axis units and missing gaps; separate preview decimation policy.

**Acceptance:** independent numeric table and plot data oracle, report pinned before newer source revision remains unchanged, corrupted source fails regeneration but archived report preserved with integrity warning, hostile note/filename escaped, no remote assets. Compare canonical report inputs/output digest excluding explicitly variable generation fields. Verify Markdown/HTML readability and complete failure visibility. No fabricated plot or screenshot.

#### D4 — Research evidence bundles and archive verification
**Depends on:** A4,D2,D3.  
**Deliver:** ZIP with canonical manifest, versioned project snapshot, protocols, observations, claims, activities, provenance, report revisions and reachable raw/derived artifacts; deterministic ordering and documented timestamp handling. Include per-file SHA-256/size, artifact semantic metadata and external dependency declarations. Verify before extraction, bounded streaming, forbid traversal/duplicate/symlink/collision/reserved names and decompression bombs. Distinguish complete, incomplete, corrupt, unsupported and verified-integrity. Stage import in new workspace/project and commit all-or-nothing references; no automatic execution or package acquisition. Verification available without creating workspace.

**Acceptance:** two equivalent exports have identical semantic manifest (archive byte equality only if ZIP metadata normalized); cross-workspace roundtrip and reference mapping; tampered manifest/content, absent file, extra unexpected entries, path attacks, resource exhaustion, interrupted import. Verify archived exact report bytes and failed runs. Independent ZIP/hash validator confirms manifest; one valid hash does not authorize file execution. Preserve raw evidence and source attribution.

#### D5 — Backup, restore and project comparison
**Depends on:** A3,B5,C4,D4.  
**Deliver:** consistent workspace snapshot of DB, schema/version, reachable blobs and settings required for interpretation, with hash manifest and explicit exclusion of transient locks/secrets. Restore into new location after preflight verification, never destructive default. Audit before/after project revision difference: added/removed/changed metadata, exact refs, claims, protocol, evidence and run statuses; separate scientific numerical comparison from metadata diff. Restore history and local namespace safely. Recovery doctor identifies missing blob, DB integrity error, interrupted staging and unsupported schema; no automatic fabrication.

**Acceptance:** backup live but quiesced writer snapshot, reopen restored workspace and compare all revisions/refs; missing/corrupt backup rejected with active workspace untouched; interruption leaves original intact; cross-platform path cases. Compare two project revisions with renamed title, new source and claim edit; exact meaningful diff, no timestamp noise unless requested. Test orphan cleanup dry-run and pinned historical root protection.

### Campaign E — Unified interactive research workstation

#### E1 — Local workspace shell and project navigation
**Depends on:** A5,B5,C5,D5.  
**Deliver:** real browser app with project dashboard, recent local revisions, create/open/archive, navigation across artifacts, protocols, activities, evidence, claims, reports and capabilities. Shared API for all mutation and validation. Session token/origin checks, loopback-only server, local assets, accessible keyboard navigation and meaningful errors. Incomplete drafts saved, execution requires explicit approval. No empty tabs advertised as completed features.

**Acceptance:** native browser creates and reopens project, edits protocol draft, freezes revision, navigates history, receives stale conflict; SDK/CLI equivalent canonical state. Test unauthorized mutation, foreign Host/Origin, invalid token, oversized request and no external network requests. Screen reader labels and keyboard focus at representative controls; preserve responsive layout on practical desktop sizes.

#### E2 — Artifact explorer and scientific inspection
**Depends on:** E1,B1,B2,B4.  
**Deliver:** upload and metadata editor, searchable paginated catalog, filters, collection navigation, typed table preview, numeric summary, safe text/array/raster inspection, artifact identity and source receipt panel, verify and download controls. Display units, exact integers, null state, source vs normalized file and preview limits. Unsupported artifacts visibly opaque. User-selected file imports only. Preview warnings and validation errors associated with correct source record.

**Acceptance:** native browser imports BOM CSV, sees exact int64 and missing state, edits metadata and retains old version, filters, paginates, verifies and downloads identical bytes; inspect inert notebook containing side effect without executing; malformed input error preserves prior project. Compare displayed values and summary to SDK artifact. Test hostile names and content with no script execution.

#### E3 — Research map, protocols and evidence review
**Depends on:** E1,C1,C5,B5.  
**Deliver:** interactive provenance graph with typed entities/activities, filter by exact version, inspect ancestors/descendants and unresolved dependencies. Editable protocol, observations, deviation log, claim/evidence linking, review queue and historical snapshots. Distinguish supports/contradicts/context edges from derivation. Include accessible table alternative and stable graph layout controls; visual layout does not change research identity. Preserve negative results and failed activities as first-class nodes.

**Acceptance:** browser constructs claim with supporting and contradicting results, reviews exact revision, edits to new draft, sees historical review and follow-head warning; graph reachable sets match SDK. Cycle rejection for derivation, related-to allowed. Missing/corrupt source warning actionable. Keyboard alternative selects graph records. Capture actual screenshot for F5 evidence.

#### E4 — Activities, comparisons and capability center
**Depends on:** E1,C2,C4,D1.  
**Deliver:** reviewed reference operation forms, explicit inputs/parameters, run approval, asynchronous progress and terminal states, cancellation and safe timeout, result preview and comparisons with units/masks/tolerance. Capability directory displays declarative entries and compatibility; no launch button for unverified adapters. Persist completed runs and recover interrupted attempts across server restart. No UI-only scientific calculations; compare authoritative results and report why incomparable.

**Acceptance:** browser runs admitted fit/integration with actual values matching SDK; seeded diagnostic repeat; cancel long test operation without later false success, recover after restart, preserve prior completed results. Compare matching/mismatch/incomparable fixtures, show failed run. Discover/remove synthetic capability descriptor and show correct state, no external process. Test disabled unsupported external rerun.

#### E5 — Report builder and complete research examples
**Depends on:** E2,E3,E4,D3,D4,D5.  
**Deliver:** report editor with pinned sections, preview and download; bundle export/verify/import, backup/restore and project comparison workflows. At least 18 editable offline research examples from §7 covering every admitted capability and artifact family, each with question, protocol, expected result, limitations and steps. Examples are not fake completed evidence: precomputed artifacts labeled fixture, actual runs distinguish execution. Include onboarding path entirely independent of other Aether packages.

**Acceptance:** browser assembles report from actual run, downloads HTML/ZIP, verifies bundle using SDK, imports into new project and inspects exact provenance; backup/restore from UI or clearly documented CLI equivalent. Gallery registry test executes each admitted reference activity across examples, validates every bundle and verifies pinned refs. Native smoke covers representative flows; static report works offline and shows limitations. All buttons meaningful, no placeholders.

### Campaign F — Evidence, packaging and qualification

#### F1 — Export, portability and offline usability gate
**Depends on:** E5.  
**Deliver:** consolidated export commands and browser controls; versioned schema documentation, machine-readable project/claim/run manifests, typed CSV/Arrow/array outputs, static plots/reports and research bundles. Clearly separate canonical exports from spreadsheet-safe views and previews. Include clean offline wheelhouse installation instructions and local browser assets. All examples carry reproducibility instructions with exact dependency/format versions.

**Acceptance:** compare SDK/CLI/browser exported artifacts with declared comparators; byte-preserving original download; canonical data no lossy JS integer conversion; static HTML no remote fetch; portable import into clean workspace; incomplete evidence explicit. Exercise supported formats and rejection paths. Verify all admitted renderers produce valid artifacts; no unsupported format silently transformed.

#### F2 — Recovery, resource limits and adversarial integrity gate
**Depends on:** F1,C4,D5.  
**Deliver:** fault-injection harness around stage, rename, DB transaction, report freeze, bundle import, backup, cancellation and worker restart. Tighten real implementation where failures found. Verify quota enforcement, bounded parsing, protected history, lock ownership and worker cleanup. Threat model documents local trusted user, untrusted imported data, browser boundary and limitations; no claim of OS sandbox or malicious host resistance.

**Acceptance:** execute crash injection at each commit boundary, hash corruption, stale expected revision, hostile archive names, duplicate entries, oversized headers/arrays/images/JSON, UI XSS/CSRF and invalid executable descriptors. Verify no published dangling refs, last committed state intact, interrupted attempts visible, no automatic execution/network. Preserve minimized counterexamples and exact repair commits. Do not change tests to conceal a failure.

#### F3 — Independent scientific and provenance qualification
**Depends on:** F2,A5,B5,C5,D5,E5.  
**Deliver:** hand-reference, independent library and property tests for identity, graph closure, run duplication, protocol history, numerical comparisons and reference activities. Property generator fixed seeds; graph oracle independently implemented, not just two wrappers around same method. Inspect scientific labels, comparison conventions, imported assertion vs observed execution and negative result preservation. Produce requirement-to-test trace matrix with actual observed artifacts.

**Acceptance:** all §6 fixtures pass with documented tolerance, including invalid cases; all critical invariants mapped to tests. At least 100 seeded small random DAGs compared to independent traversal and all directed simple four-vertex graphs checked against independent topological criterion if feasible; record actual scope. Numerical reference reruns independently calculate expected results. No test-only patch satisfies absent UI or functional behavior. Run scoped CI here; full native matrix reserved for F5.

#### F4 — Performance evidence, graphical README and rights
**Depends on:** F1,F2,F3.  
**Deliver:** measured §8 workload results (minimum three repeats, semantic checks before timing, CPU/OS/Python/dependency config, peak allocation/RSS convention). Profile bounded catalog/query/graph and archive operations; publish actual raw observations including failures. Graphical README with architecture diagram, actual computed plots, genuine UI screenshots from verified execution, features, quickstart and known limits. Include MIT or justified license, third-party notices, resolved dependency inventory, example provenance and local asset rights. No claims of native install binaries unless built and tested.

**Acceptance:** reproduce timing command; compare same semantics and seed; no fabricated benchmark or screenshot; link raw data and source SHA, disclose measurement exclusions. Confirm README links and paths, wheel package data, license files and all offline resources. Rights inventory explicitly distinguishes project license from dependency redistribution permission. No arbitrary performance threshold retroactively changed to pass; report deviations.

#### F5 — Exact-revision full release qualification and closure
**Depends on:** F1,F2,F3,F4.  
**Deliver:** freeze candidate, audit 30 package anchors individually, full native Windows/Ubuntu × Python 3.11/3.12 clean wheel matrix, installed-path import, no-index install, dependency check, full tests and browser smoke, CLI parity, critical independent rerun, artifact hashes and report. Record exact SHA, environment, commands, test totals/skips/failures, license inventory and screenshots. Preserve exact original master handoff, roadmap G–L, release notes, requirement register and checkpoint. If runtime/test change after qualification, requalify changed exact SHA. Docs-only descendant evidence equivalence must be demonstrated by diff, not imply rebuilt wheel.

**Acceptance:** every mandatory anchor VERIFIED only from actual functional and evidence checks; optional skips clearly classified; unresolved hard criterion blocks qualification even with green CI. No main merge, tag or publication without explicit approval. Final report states limitations, failures repaired, remaining unqualified conditions and actual source state. CI uses offline runtime guards and browser network interception; no claim of OS air-gap unless independently verified. G–L remain OPEN.

## 5. Advanced release — campaigns G–L

Execute only after F5 and explicit continuation approval. Each package inherits the same implementation, tests, documentation and evidence contract. None is a prerequisite for the standalone A–F release. Optional components must fail independently; a missing external workstation cannot prevent catalog access or archive verification.

### Campaign G — Versioned adapters and trusted local capability execution

#### G1 — Adapter specification and conformance kit
**Depends on:** F5.  
**Deliver:** versioned adapter interface for discovery, describe, validate input, prepare execution, run/poll/cancel where supported, collect artifacts and translate diagnostics. Define stable capabilities, semantic schemas, resource hints, supported versions and purity/side-effect flags. Distinguish declared compatibility from observed conformance. Supply a separate mock adapter with real deterministic computation, delayed completion, deliberate failure and cancellation. External adapter registration is local explicit trust, never activated by imported content.

**Acceptance:** conformance suite covers missing/malformed version, unsupported operation, schema mismatch, late result, unavailable dependency and correct output. Test adapter discovery without executing untrusted descriptors. Publish actual contract, state mapping and compatibility range. Mock adapter is not proof of actual Aether interoperability.

#### G2 — Explicit local launch and supervised adapter processes
**Depends on:** G1.  
**Deliver:** user-approved adapter registrations with fixed executable path/entry point, implementation digest, argument vector, working directory, environment allowlist and capability permissions. No shell expansion, project-supplied commands, automatic install or unrestricted filesystem probing. Use subprocess supervision and platform-specific process cleanup as verified; approved external code has local user permissions, not a sandbox. Show exact launch plan and require explicit consent for changed registration. Record stdout/stderr with size limits and structured result manifest.

**Acceptance:** launch known fixture on Windows/Ubuntu; reject executable change, unsupported path, shell metacharacter substitution, unauthorized invocation and malicious descriptor. Timeout/cancel tested, including child-process behavior and any unsupported cleanup. Do not retry side effects automatically after ambiguous termination. Never claim hard isolation without OS enforcement.

#### G3 — Actual scientific workstation exchange adapters
**Depends on:** G1,G2,D2.  
**Deliver:** inspect and pin actual source contracts for at least three independently installed scientific tools when available; prioritize AetherData, AetherMesh and one scientific solver. Build adapter-specific schema mapping and version constraints; prefer neutral files and documented CLI rather than importing internals. Preserve unknown metadata, units, axis conventions, failure taxonomy and source SHA. No changes to target projects unless separately authorized; absent adapters are BLOCKED, not simulated as qualified.

**Acceptance:** run genuine installed versions with reference inputs, compare output against direct standalone invocation and independent known values, import output and lineage. Reject incompatible version/units and missing executable. Roundtrip where format supports it; report lossy mappings explicitly. Preserve evidence per adapter, do not claim all ecosystem coverage from three tests.

#### G4 — Notebook, experiment and workflow run adapters
**Depends on:** G1,G2,C3.  
**Deliver:** inspect actual AetherNotebook, AetherExperiment and AetherWorkflow contracts, use independently installed versions and optional adapter packages. Delegate notebook code authorization and kernel execution to notebook tool, trial scheduling to experiment tool and DAG execution to workflow tool. Import exact run identity, logical trial/node attempts, seed, outputs, statuses, cache/retry semantics and provenance without flattening failures. For unsupported versions retain inert imported artifact. Never auto-execute notebook because an adapter is installed.

**Acceptance:** one real native flow per available adapter with independent direct execution comparison; failed/partial experiment and blocked workflow descendants preserved, no cache hit as new replicate; notebook trust prompts and explicit approval tested. Missing repositories or unimplemented contracts marked BLOCKED with exact prerequisites. Cross-adapter roundtrip of neutral artifacts verified, not assumed.

#### G5 — Adapter lifecycle, compatibility and isolation gate
**Depends on:** G1,G2,G3,G4.  
**Deliver:** adapter inventory with declared/observed compatibility, upgrade diff, explicit disable/unregister, version-pinned historical runs and health checks only when authorized. Preserve historical descriptor and adapter digests. Prevent stale registration from silently switching executable or schema. Conformance report aggregates actual tool versions and supported feature subset. Optional adapters cannot compromise standalone functionality if absent or failing.

**Acceptance:** install/uninstall/upgrade fixture, unavailable historical version, concurrent registration conflict, process crash, malformed output and changed binary; no automatic execution at startup. Run scoped native adapter tests; report blocked adapters separately and do not close G5 if mandatory chosen adapters are not observed. Test core offline operation with all optional packages absent.

### Campaign H — Multidisciplinary research plans and execution coordination

#### H1 — Research plan contracts and target closure
**Depends on:** F5,G1.  
**Deliver:** versioned plan referencing protocol, required evidence slots, target artifact types and explicit activity dependencies. Compile purely declarative requirements into validated plan summary; AetherWorkflow remains authoritative for executable graph scheduling. AetherLab may construct neutral graph proposal only for verified operation/port schemas. Preserve user goal, exact dataset version, execution authorization and unresolved requirements. No hidden control flow or silently inserted conversion.

**Acceptance:** valid small plan, unresolved adapter, missing evidence slot, type mismatch, cycle and multiple producers rejected or marked blocked; target closure compared to independent traversal. Changes in display layout do not change plan semantics. Imported plan is inert. Export proposal and verify roundtrip without launching anything.

#### H2 — Delegated workflow execution and lifecycle mapping
**Depends on:** H1,G4,G5.  
**Deliver:** submit an explicitly approved immutable plan to the qualified workflow adapter, monitor states and collect exact manifest/artifacts. Record plan-to-external-run mapping, authorization, retries and ambiguous completion. Avoid implementing parallel second DAG engine; no progress fabricated from elapsed time. Cancel through adapter if supported; distinguish cancellation requested from confirmed. Recover after Lab restart by querying exact known external run IDs, not blind relaunch.

**Acceptance:** actual two-branch workflow through adapter, direct invocation parity, failure/blocked descendants, cancel and disconnect recovery; duplicate submission avoided via supported idempotency or explicit ambiguity handling. No claim exactly-once computation. Verify unsupported workflow version remains blocked and Lab catalog remains usable.

#### H3 — Delegated experimental campaigns and evidence aggregation
**Depends on:** H1,G4,C5.  
**Deliver:** build approved experiment request with frozen design, seed/replication policy, outcome definitions, input artifacts and budgets; delegate to qualified experiment engine. Import trial IDs, attempts and design metadata; preserve independence structure and failed/missing cells. Aggregate descriptive status counts and link actual scientific summaries without recomputing inference under unsupported assumptions. Distinguish campaign from experiment run and repeat from independent replicate.

**Acceptance:** real small factorial and seeded study using adapter; compare direct experiment results; retry not counted twice, partial/cancelled campaign retained, incompatible metric cannot combine. Re-import campaign without duplication. Verify planned vs observed denominators and missingness diagnostics, including all-failed condition.

#### H4 — Cross-workstation typed handoffs and provenance assembly
**Depends on:** H2,H3,G3.  
**Deliver:** typed interchange between qualified tools, explicit metadata mapping, optional reviewed unit conversion via a designated conversion operation, artifact checksum verification and immutable handoff receipts. Assemble cross-project lineage with exact origin namespaces and external versions. No silent schema coercion; incompatible artifact remains inspectable but not connected. Delegated operations remain owned by their tools.

**Acceptance:** one genuine end-to-end multidisciplinary sequence using at least two external tools plus Lab, e.g. typed data preparation -> solver -> report, independently compare intermediate/final values; verify unit, axis and missingness preservation. Deliberately incompatible artifact blocked; source modification after freeze does not affect execution. Missing tools produce actionable blockers, not fake successful integration.

#### H5 — Integrated campaign recovery and acceptance gate
**Depends on:** H1,H2,H3,H4.  
**Deliver:** research-plan history, explicit execution approvals, dependency and provenance completeness, resumable import of external evidence, cancel/interrupt state reconciliation, resource accounting and integrated report. Keep Lab state authoritative only for local catalog and submitted requests; external tool states remain source-attributed. Recovery dashboard flags ambiguous launches and avoids duplicate side effects.

**Acceptance:** kill Lab during delegated run, reconnect without duplicate logical submission, recover completed artifacts or explicit unknown status; corrupt output refused, partial branches preserved, same campaign reimport idempotent. Verify all admitted handoff contracts and exact adapter versions. Document what could not be reproduced independently. Scoped CI and genuine integrated evidence required.

### Campaign I — Advanced scientific knowledge and research assessment

#### I1 — Structured literature and citation management
**Depends on:** F5,B4,C5.  
**Deliver:** offline user-imported BibTeX/CSL-style bibliographic metadata, identifiers, author lists, publication versions, notes and citation-to-claim links. Preserve raw metadata and uncertainty; deduplicate cautiously on exact verified identifiers, not title similarity alone. No automatic external lookup, generated citation or claim verification. Store citation style assets locally with license. User can export neutral bibliography.

**Acceptance:** fixtures with same title/different authors, preprint and journal versions, invalid identifiers, Unicode names and duplicate imports. Verify exact source fields and stable references; unresolved citation flagged, no invented author/year/DOI. Import/export parity under documented schema subset and user-visible loss report.

#### I2 — Research knowledge graph and semantic queries
**Depends on:** I1,B5.  
**Deliver:** typed relations among questions, hypotheses, methods, variables, literature, artifacts and claims, including contradiction and context. Bounded declarative query grammar for relation types, path depth, provenance and version policies; no arbitrary SQL or network. Distinguish user-defined ontology tags from scientific facts. Query explanations list actual matching records and relation provenance.

**Acceptance:** independent traversal/query oracle on synthetic graph, path depth limits, cyclic citation relations, missing metadata, contradictions and multiple versions; no infinite loops or inferred causal relation. Export neutral node/edge tables and roundtrip exact relation types. Test query injection and bounded result pagination.

#### I3 — Evidence matrices and systematic review workflow
**Depends on:** I1,I2,C5.  
**Deliver:** user-defined inclusion/exclusion criteria, screening decisions, reason codes, duplicate grouping, study/experiment units, extraction templates and evidence tables. Preserve excluded records and conflicting assessments; reviewer decisions explicitly attributable. Version review protocol and distinguish exploratory additions. No automatic quality score or meta-analysis unless separately qualified; repeated publications of same study not automatically independent.

**Acceptance:** synthetic screening with duplicates, conflicting decisions, missing outcomes and protocol amendment; count reconciles imported, screened, excluded, included and unresolved under stated counting rule. Export evidence matrix with exact sources. No fabricated risk-of-bias or significance claims. Reopen review and reproduce counts after revision.

#### I4 — Method comparison and cross-study reproducibility assessment
**Depends on:** I3,C4,H4.  
**Deliver:** explicit comparison of method versions, datasets, experimental units, assumptions, metric definitions, environment and tolerances. Support comparable quantitative outputs and qualitative incompatibility records; preserve uncertainty where supplied, never combine incomparable effects. Build reproducibility matrix distinguishing same-input rerun, independent implementation, independent data and not attempted. Evidence ratings are user-defined transparent rubrics, not universal truth ranking.

**Acceptance:** matching same-input rerun, independent method with agreed metric, different dataset, incompatible outcome/units and missing interval fixture; correct comparison classifications. No automatic aggregation of dependent studies. Independent calculation of numerical discrepancy; provenance link to exact runs. User rubric changes create new assessment revision.

#### I5 — Research integrity and knowledge assessment gate
**Depends on:** I1,I2,I3,I4.  
**Deliver:** consolidate literature, extraction, claim and assessment exports; verify citation completeness, duplicate handling, review status, contradictory evidence and provenance. Add review dashboards and cross-version differences. Document methodological limitations, including no automated peer review and no scientific truth guarantees.

**Acceptance:** end-to-end synthetic literature-to-claim review with both supportive and contrary evidence, source revisions, exclusion reasons and reproducibility records. Every derived count independently reconciles. Attack missing references, forged labels, stale approvals and duplicate source identity. Preserve original review protocol and all negative evidence. Gate cannot be passed solely by visual interface tests.

### Campaign J — Durable large-scale research libraries and optional resources

#### J1 — Large catalog indexing and bounded incremental scans
**Depends on:** F5,B4.  
**Deliver:** qualify larger catalog tiers (proposed 100,000 then 1,000,000 metadata records as measured), incremental index updates and snapshot pagination, background jobs only within actual application process. Keep source records authoritative; bounded batches, checkpoint cursors and query plans. Do not load all blobs or graph into memory. Expose measured limits and fallback behavior; no unbounded indexing of user filesystem.

**Acceptance:** compare indexed and independent sampled brute-force results, snapshot pagination under concurrent edits, cancellation/restart rebuild, corruption/recovery, deterministic duplicate handling. Measure time, disk and peak memory per tier; unsupported tiers explicitly rejected. Preserve exact workloads and environment; do not claim million-record readiness without executed benchmark.

#### J2 — Streaming artifact archive and storage tiers
**Depends on:** J1,D4,D5.  
**Deliver:** bounded streaming archive export/import, chunked hashing, resumable verification journal and optional user-approved external local storage roots. Immutable artifact identity independent of physical location, but location availability tracked. No auto-delete or silent migration. Atomic move/copy semantics scoped to same/different filesystem; verify copy before catalog switch, old copy retained until explicit cleanup. Cold content unavailable states visible.

**Acceptance:** large synthetic artifacts without full-memory allocation, interrupted copy/restart, disk-full and missing storage root, duplicate content, hash mismatch and path escape; original remains intact. Compare manifest parity across storage tiers. Measure throughput and RSS; verify quotas and explicit retention. Network filesystems not supported unless separately qualified.

#### J3 — Long-running campaigns and external execution reconciliation
**Depends on:** H5,J2.  
**Deliver:** durable campaign monitoring cursor, bounded status polling only for explicitly approved local adapters, event deduplication, checkpointed artifact ingestion and retry policy based on observed adapter capabilities. Preserve ambiguous outcomes and never automatically restart non-idempotent operations. Controller state recovery does not claim remote survival beyond actual adapter contract. Allow pause monitoring independently from cancellation of external computation.

**Acceptance:** multi-hour behavior simulated by deterministic clock/test fixture and at least one real bounded long-run integration; restart during ingestion, duplicate/out-of-order status events, external job disappearance, disk exhaustion. No duplicate trial IDs or unacknowledged cancellation. Report actual observed run duration, distinguish simulation from real execution evidence.

#### J4 — Optional AetherGrid resource delegation
**Depends on:** G5,H5,J3.  
**Deliver:** inspect and pin actual AetherGrid API and supported job formats, implement optional explicit resource discovery and delegated requests only where supported. No new distributed scheduler, no unrestricted remote code submission, no implicit data transfer. User approves resource endpoint, exact artifacts and privacy scope; manifest identifies remote environment and transfer checksums. Missing AetherGrid or unsupported format is BLOCKED. Local core unaffected.

**Acceptance:** actual qualified Grid integration on controlled test nodes if available; checksum parity, resource unavailability, disconnect, cancellation and ambiguous completion; no data transfer without explicit approval. Compare delegated output with local reference. Preserve network scope and security limitations. Mock test proves adapter contract only, not real distributed qualification.

#### J5 — Durability and scalability gate
**Depends on:** J1,J2,J3,J4.  
**Deliver:** consolidated large-library and campaign performance/recovery evidence, retention settings, verified backup/restore across storage tiers and optional resource integration. Publish measured tiers, unsupported workloads and resource ceilings. Maintain offline standalone mode with all remote integrations disabled.

**Acceptance:** fault-injected recovery at storage/catalog/job boundaries, exact manifest parity, no lost committed references or duplicate trials; independently verify sampled large archives and full manifests. Measured memory/time with repeat timings. J4 evidence required if claiming full J closure; otherwise register blocker or explicit user-accepted deviation. No silent downscaling of workload to advertise capacity.

### Campaign K — Neutral research interoperability and collaboration

#### K1 — Research object packaging and standards mappings
**Depends on:** F5,D4,I2.  
**Deliver:** research-object interchange mapping to selected documented standards such as RO-Crate/BagIt or equivalent after inspecting exact official version and validating semantics. Native canonical manifest remains authority; export maps identities, checksums, attribution, licenses, provenance and limitations with explicit unmapped fields. No claim compliance without appropriate validator. No network required to verify bundled schemas.

**Acceptance:** external independent validator if available, roundtrip supported subset, compare exact hashes and relation IDs, invalid manifest and missing metadata rejection. Unknown extension preserved inertly where possible. Record standard version, validator command and output; if validator unavailable, status limited to internal mapping tests, not certified compliance.

#### K2 — Cross-project collections and shared immutable resources
**Depends on:** K1,J2.  
**Deliver:** workspace-level artifact references, explicitly shared collections and cross-project lineage with access scoped to local workspace; immutable shared bytes, per-project metadata and receipts. Export selection closes required dependencies without leaking unrelated projects. Dependency pinning prevents deletion of referenced blob; clone/fork semantics explicitly distinguish new local identity from same origin evidence.

**Acceptance:** two projects reference same physical blob with different metadata, one archived/deleted (under explicit approval) while other intact; selected export contains required refs but no unrelated private artifact. Test missing external project placeholder and namespace collision. Verify quota accounting and protected roots, export lineage with exact versions.

#### K3 — Portable project exchange and explicit merge conflicts
**Depends on:** K1,K2,D5.  
**Deliver:** offline exchange of research revisions via signed-off manifest (hash integrity only unless actual signature system added), common ancestor detection and three-way merge for supported metadata/collections. Scientific artifacts immutable, conflicting claim/protocol revisions not automatically reconciled. Preserve both branches and attributable decisions. No centralized server or real-time multiuser editing required; conflicting IDs distinguished by origin.

**Acceptance:** nonconflicting edits merge, conflicting claim text/units flagged, missing common ancestor produces explicit import-as-fork or refusal, duplicate packet idempotent. Independent three-way merge fixture and history parity. No silent last-writer-wins and no false signature/authorship assurance. Imported project remains inert.

#### K4 — Local review collaboration and optional signed evidence
**Depends on:** K3,I5.  
**Deliver:** portable reviewer annotations, signed evidence manifest option using mature reviewed cryptographic library and user-managed keys if justified. Separate signature verification of exact bytes from trust in signer identity or scientific correctness. Key generation/storage/rotation/revocation policy explicit; never export private keys in bundles. If signatures not implemented, retain integrity-only manifests and mark optional capability unavailable; user-defined reviewer identities not cryptographic identity proof.

**Acceptance:** cross-workspace review import preserves exact revision and source; stale review cannot approve changed content. For enabled signatures, verify valid/modified/wrong-key manifest, missing trust anchor, revoked/unknown key status and no secret leakage. Test unsigned archive still works with visible state. No network trust service assumed.

#### K5 — Interoperability and collaborative research gate
**Depends on:** K1,K2,K3,K4.  
**Deliver:** publish exchange schemas, supported standard mappings, tested conformance fixtures, cross-project and offline review workflow, privacy controls and conflict evidence. Preserve exact historical versions, citation links, source attribution and negative results across import/export. Audit interoperability claims against actual observed tooling.

**Acceptance:** two independent clean workspaces exchange selected projects, apply nonconflicting review edits, detect conflicting protocol, verify integrity and report reproducibility. External standards validator result where claiming compliance. No unrelated data exported, private keys or absolute local paths leaked. Full roundtrip of supported subset with explicit losses; blocked conditions and optional unverified features recorded.

### Campaign L — Advanced unified workstation and final qualification

#### L1 — Multidisciplinary laboratory dashboard and research navigation
**Depends on:** G5,H5,I5,J5,K5.  
**Deliver:** integrated browser workspace for cross-project search, capability health, research plans, campaign status, evidence/claim review and large artifact collections. UI displays actual adapter states and observed results only; no fabricated availability. Accessible navigation, virtualized tables/graphs, bounded requests and clear distinction between local and delegated operations. Preserve offline view when external tools unavailable.

**Acceptance:** native UI smoke traverses actual integrated research flow, filters large catalog, recovers paused monitoring, shows unavailable adapter and unresolved conflict; keyboard alternative and readable status labels. Compare counts/metrics against SDK. Record genuine screenshots and measured performance, no mock images labeled product output.

#### L2 — Advanced research reports and publication packages
**Depends on:** L1,I5,K5.  
**Deliver:** report layouts, cross-project evidence appendices, figure grids, bibliography, method/reproducibility tables and exported publication-ready HTML/Markdown plus optional PDF if mature local renderer qualified. Preserve exact source pins and archived versions. Redaction/export selection explicit and previews show excluded artifacts; no automatic author/citation creation or remote rendering.

**Acceptance:** regenerate equivalent report from frozen inputs, verify numerical table/figure data, contradictory evidence and limitations visible, no leaked excluded project, offline viewing. For optional PDF, inspect actual pages and verify searchable text/figures and no remote resources. Missing renderer accurately reported. Compare artifact manifests and archive hashes.

#### L3 — Extension architecture and compatibility lifecycle
**Depends on:** L1,G5,K5.  
**Deliver:** separately installed optional view/import/adapter extensions with explicit contracts, capability registration and user trust; reviewed local dependencies, no project-controlled import or automatic installation. Version compatibility policy, migration test matrix, extension disable/recovery and documentation. No extension may mutate core evidence without shared validation/transactions. Avoid generic plugin sandbox claims.

**Acceptance:** sample reviewed extension executes actual supported operation, malformed outputs rejected, incompatible version or removed extension leaves historical artifacts inspectable. Upgrade/rollback preserves workspace and disabled extensions cannot run. Native conformance suite and rights inventory. Attack untrusted manifest activation and uncontrolled import path.

#### L4 — Native packaging, upgrades and long-term recovery
**Depends on:** L1,L2,L3,J5.  
**Deliver:** native Windows/Ubuntu installation packages or clearly scoped install distributions with local assets, checksums, uninstall behavior, migration/backup and offline wheelhouse. Qualify actual packaging tools and redistribution rights; no elevated permissions by default. Upgrade retains workspaces and immutable evidence; rollback from backup documented. Archive longevity tests with old supported schema versions and missing optional adapters.

**Acceptance:** install/run/uninstall on clean native machines or hosted native runners, verify user data not removed, upgrade old fixture, failed migration recovery, offline startup, missing optional components. Document actual OS/version/hardware scope and package hashes. No signature or installer certification unless actually observed. Preserve previous releases and manifests.

#### L5 — Final 60-package qualification and release dossier
**Depends on:** L1,L2,L3,L4.  
**Deliver:** full audit of A–L (60 packages), exact-revision native matrix, installed package smoke, independent scientific/provenance oracles, actual adapter and distributed evidence where required, archive/migration tests, rights inventory and reproducible benchmark suite. Final comprehensive graphical README and architecture map, release notes, artifact hashes, unresolved limitations, requirement/evidence ledger, continuation checkpoint. Review prior failures and compare current behavior to reference release.

**Acceptance:** every mandatory anchor VERIFIED only from actual execution and observed evidence or explicitly USER_ACCEPTED_DEVIATION; blockers remain visible. Exact candidate SHA and artifact correspondence proven. Core independently usable without optional integrations; full integrated claim only for verified adapters/versions. No merge/tag/release absent explicit authorization. Never report all 60 closed with unresolved mandatory conditions.

## 6. Mandatory reference fixtures and independent oracles

These are proposed reference expectations, not implementation results. Implement fixtures as editable JSON/projects and binary inputs where appropriate; calculate independent expected values in tests. Reference tolerance default for small well-conditioned floating computations: atol=1e-12, rtol=1e-10 unless explicitly justified. Exact hashes, integers, IDs and masks are not approximate.

### R1 — Byte identity and semantic distinction

Raw bytes `abc` (three ASCII bytes, no newline) have SHA-256 `ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad`. Import twice under different source names: one raw blob, two receipts. Attach same bytes as quantity `length` unit `m` versus `cm` in a metadata fixture: different semantic refs even though bytes equal. Neither equality nor conversion inferred. Modify one byte and require hash mismatch. Run independent hashlib oracle, canonical metadata order permutation and signed-zero policy fixture. Catalog reference must not follow filename changes.

### R2 — Exact table semantics

CSV UTF-8 BOM fixture: headers `id,value,note`; rows `(9007199254740993,1.25,"a,b")`, `(9007199254740994,NULL,"")`, `(9007199254740995,-2.50,"NULL")`. Encode the null token explicitly and distinguish quoted literal according to declared import policy; if parser cannot distinguish quote state, choose a separate configured token or reject ambiguous input, never silently merge meanings. Decimal scale two, exact signed int64, source row order, explicit null mask `[false,true,false]` for value. Sum of nonmissing values = -1.25, count=2. Browser must display exact IDs and separate null vs empty string. Original bytes remain unchanged; normalized table carries provenance.

### R3 — Finite descriptive statistics

Array `[1,2,3,4,5]`: n=5, sum=15, mean=3, sample variance=2.5, population variance=2, min=1, max=5. State variance convention; if n=1 sample variance undefined, not zero. `[1,null,3]` under explicitly approved omit policy: observed n=2, missing n=1, mean=2; default no implicit omission. Test constant, negative, empty, extreme finite input and nonfinite refusal. Compare to independent rational calculation for small integers.

### R4 — Least-squares and numerical diagnostics

x=[0,1,2,3,4], y=[1,3,5,7,9], intercept included: coefficients `[1,2]`, residual vector zero within tolerance, SSE zero within tolerance. Do not promise meaningful t-statistic when residual variance zero. Add collinear predictor 2*x: rank-deficient design must report nonidentified/invalid, no arbitrary unique coefficients. Independent normal-equation or hand solution on well-conditioned reference only, implementation uses stable least-squares. Compare exact feature order and units; do not infer causal effect.

### R5 — Trapezoid and stochastic diagnostic

x=[0,1,2,3], y=[0,2,4,6] yields trapezoid integral 9; irregular x=[0,0.5,2], y=[0,1,4] yields integral 4. Units multiply x and y if explicitly defined, otherwise unknown. Duplicate/nonmonotonic coordinates refuse under admitted ordered axis contract. For seeded normal diagnostic, pin NumPy bit generator and algorithm/version; compare independent invocation of qualified generator for same seed, not a hardcoded cross-version sequence. Same seed repeat must match admitted comparator; different seed separate run identity. No random sample interpreted as validated physical data.

### R6 — Numeric comparison and incompatibility

Reference b=[1,10], candidate a=[1.0001,9.999]; atol=0.0002, rtol=0.0001: both pass (thresholds 0.0003 and 0.0012). With atol=0, rtol=0.00001 both fail. Permuted axes, different units, different null masks, different metric definitions -> incomparable even if numeric values equal. Exact integer IDs never use tolerance. Extreme b=-1e308, a=1e308 must not pass through overflow (stable comparison or explicit range refusal). Null and nonfinite policy tested. Record maximum discrepancy and failing indices. Compare to independent Decimal reference where practical.

### R7 — Provenance and graph reachability

Entities `raw`, `clean`, `fit`, `plot`, `unrelated`; activities `normalize`, `estimate`, `render`. Edges raw->normalize->clean->estimate->fit->render->plot. Ancestors of plot are {raw,normalize,clean,estimate,fit,render}, unrelated excluded. Add branch clean->render (additional input), no double-counting nodes. Adding plot->normalize creates cycle and must reject. Citation relations clean cites fit and fit cites clean allowed separately. Compare against independent queue traversal and graph oracle. For four labeled vertices there are 12 possible directed edges without self-loops, 4096 graphs, 543 DAGs; optional exhaustive test cross-check independent topological elimination against permutation existence. Do not infer this validates all possible graphs.

### R8 — Protocol, claim and observation identity

Freeze protocol p1, collect obs1 and obs2 with same value but independent logical unit IDs. Duplicate import of obs1 creates receipt only. New protocol p2 changes expected tolerance; p1 and its observations remain immutable. Claim c1 links supporting obs1 and contradictory obs2 (scientific interpretation is user-provided), reviewer records c1 revision. Editing claim creates c2 draft; old approval not transferable. New dataset version leaves pinned c1 historical evidence unchanged, follow-head policy reports stale. Missing/corrupt obs artifact yields integrity warning and blocks new qualified review; old record not erased. Independent count expected: two logical observations, three receipts after duplicate import.

### R9 — External run identity and trust

Import run `(origin=A, run=r1)` completed with exact input/output refs; repeat identical manifest -> one logical run, two receipts. Same run ID origin=B distinct. Same origin/run differing manifest conflict. External success label and matching hashes produce verified-integrity only; local native execution count remains zero. Missing output -> incomplete. A failed external run retained without invented outputs. Import inert notebook containing file-write code: verify marker file never created. Descriptor containing shell text remains inert or rejected; no subprocess or network triggered.

### R10 — Atomic archive, backup and recovery

Construct project with two revisions, one failed activity, one claim, one static report and raw/derived artifact. Export, independently verify each ZIP member SHA-256 and length, import to new workspace, compare exact content and origin mapping. Mutate one byte, add unexpected member, duplicate name, `../escape`, drive path, symlink entry or oversized expansion: refuse without changing existing workspace. Fault inject after staging/rename/before DB commit; verify old revision intact, orphan safe, no dangling reference. Backup/restore to separate directory; corrupt backup rejected. Crash after successful commit preserves completed state under tested process-failure model.

## 7. Mandatory gallery — 18 editable research projects

Each includes description, question, protocol, inputs, steps, expected result and limitations. Use synthetic data with clear rights; fixture artifacts precomputed are labeled, and execution evidence is produced by actual operations. No external workstation required. Gallery acceptance tests validate every example and execute the relevant built-in activities, not just check file existence.

| ID | Project | Required demonstrable capability |
|---|---|---|
| EX01 | First laboratory | Create/open project, diagnostic activity, inspect manifest |
| EX02 | Duplicate source archive | Raw deduplication, separate receipts and metadata versions |
| EX03 | Precision-sensitive measurements | Exact integer/decimal CSV and missingness preview |
| EX04 | Descriptive measurements | Mean, variance conventions and missing-data policy |
| EX05 | Calibration line | Least-squares fit, residuals and rank failure |
| EX06 | Integral of a linear signal | Trapezoid integral, axes and units |
| EX07 | Seeded numerical diagnostic | Repeat versus independent run distinction |
| EX08 | Comparing numerical evidence | Within tolerance, mismatch and incompatible units |
| EX09 | Research protocol amendment | Frozen revision, deviation and exploratory label |
| EX10 | Contrary evidence | Support/contradict links and local review revision |
| EX11 | Multistep lineage | Diamond graph, upstream/downstream navigation |
| EX12 | Failed computational study | Failure record, incomplete result, recovery diagnostics |
| EX13 | External run intake | Declared versus observed status, duplicate run receipt |
| EX14 | Inert scientific notebook | Inspect cell source without executing it |
| EX15 | Capability discovery | Synthetic descriptor available/conflict/unavailable states |
| EX16 | Searchable research collection | Tags, filters, exact version and snapshot pagination |
| EX17 | Pinned scientific report | Actual plot/table, claim, limitation and immutable snapshot |
| EX18 | Portable laboratory archive | ZIP verify/import and consistent backup/restore |

## 8. Benchmark protocol and proposed workloads

Benchmarks are not acceptance evidence until run. Pin source revision, Python, dependencies, OS/CPU/RAM, thread settings, seed and input generator. Verify same semantics before timing; record warm-up, at least three repeats, median and range, actual peak RSS or Python allocation convention, disk size and I/O notes. Never compare different semantics, cache state or data size as equal work. Use realistic and adversarial distributions. Starting limits from §1.3 may be reduced for low-memory hardware only with documented workload label; do not silently substitute smaller tests. Performance target is usability, not claimed state of the art.

| Workload | Fixed proposed baseline | Semantic check |
|---|---|---|
| W1 catalog import | 1,000 metadata records, 100 distinct 64 KiB blobs, repeated receipts | exact blob/receipt/ref counts and digests |
| W2 search | 10,000 synthetic records, 20 fixed queries, 50-row pages | brute-force reference IDs and deterministic ordering |
| W3 graph | 5,000 nodes, 10,000 DAG edges, 20 ancestor/descendant queries | independent reachable sets and cycle rejection |
| W4 table intake | 100,000 rows × 8 columns, typed null/decimal/int | exact schema, row count, mask and selected values |
| W5 reference activities | 20 fixed fits/summaries/integrations, bounded arrays | independent numeric oracle, failure count |
| W6 archive | 100 blobs × 1 MiB, mix repeated/unique, 1,000 records | manifest parity and hash verification before/after |
| W7 backup/restore | 2,000 records, 100 MiB reachable unique content | exact history, refs and integrity after reopen |
| W8 report | 20 sections, 10 plots, 5 tables, 100 linked records | correct source pins, output hashes and displayed values |

CI benchmarks may use smaller smoke workloads distinctly labeled. Native qualification does not require user-specific hardware unless specifically requested. Upstream deprecation warnings reported, not automatically treated as scientific failures; actual numerical warnings require explicit status policy. Avoid expensive full matrix on each package; use focused tests per increment, full matrix at F5 and L5 only except repair of a failed relevant gate.

## 9. Development plan, release gates and evidence format

### 9.1 Repository procedure

Inspect actual target repository existence, default branch, Git history, instructions (`AGENTS.md`, `CLAUDE.md`), manifests and CI. If empty, bootstrap only within authorized target and create a feature branch from verified main. If already implemented, map actual behavior against this specification and preserve valid functionality and evidence. Do not overwrite history, modify other repositories or silently change product scope. Commit coherent increments after observed scoped checks. No force pushes, no merge/tag/release without explicit approval. Record baseline and current branch SHA, exact commands and findings in `CHECKPOINT.md` after each package. Reuse mature libraries rather than implementing a redundant scientific stack. Prioritize core algorithms/data contracts and persistence before UI; application trust boundaries and data integrity are part of correctness, not deferred enterprise bureaucracy.

### 9.2 Requirement register

Use `docs/REQUIREMENTS.md` with 60 rows, each exact package ID and dependencies, acceptance anchors, implementation file/test links, observed evidence record IDs and state. States: OPEN, IMPLEMENTED_UNVERIFIED, VERIFIED, BLOCKED, USER_ACCEPTED_DEVIATION. No green blanket status. Each mandatory criterion must be addressed; partial fulfillment remains IMPLEMENTED_UNVERIFIED or BLOCKED. User-accepted deviation requires explicit decision and scope, never infer from silence. An unavailable optional dependency is not a mandatory failure only when genuinely optional by specification and absence path passes. Do not claim enabled capability works if never executed. F5 closes A–F only; G–L remain OPEN unless separately authorized and qualified.

Per evidence record: exact commit SHA, package and criterion, command/tool, timestamp, OS/hardware/runtime/dependency versions, input hashes/seed, expected and actual output, status/pass/fail/skip reason, warnings, artifacts SHA-256 and durable location, limitations. Preserve failed attempts and repaired commits. Raw CI artifact expiry recorded; persist small manifests and key numeric outputs in repository. Don't claim binary artifact independently downloaded if connector only provides metadata. Distinguish observed test, independent numerical oracle, source review, mock integration and actual external adapter execution. Test counts include reruns separately, not misrepresented as unique tests.

### 9.3 Qualification commands (adapt to actual implemented interfaces)

```bash
python -m pip wheel --no-deps --wheel-dir dist .
python -m pip download --only-binary=:all: -c constraints.txt --dest wheelhouse dist/aetherlab-<version>-py3-none-any.whl
# In fresh environment outside source tree:
python -m pip install --no-index --find-links wheelhouse -c constraints.txt aetherlab
python -m pip check
aetherlab doctor --json
aetherlab workspace init ./qualification-lab
aetherlab project new --workspace ./qualification-lab --title "Qualification"
python -m pytest -q
```

Commands are illustrative; actual CLI and wheel/test dependencies must be verified and documented. Wheelhouse should contain built project wheel and test/browser optional wheels as required. Check installed package location to prevent tests accidentally importing source checkout. Browser runtime acquired in setup, then test loopback requests only; Python socket guard and browser request routing explicitly scoped, not OS-level airgap. Native Windows and Ubuntu runners both Python 3.11 and 3.12. Capture screenshots of actual workbench, full test XML, environment inventory, wheel digest and critical fixture reruns. If real external adapters are advanced and unavailable, do not imply their qualification in initial release.

### 9.4 Minimum repository deliverables

`pyproject.toml`, `constraints.txt`, `src/aetherlab/`, `tests/`, `examples/`, `scripts/`, `.github/workflows/`, `README.md`, `LICENSE`, `THIRD_PARTY_NOTICES.md`, `AGENTS.md`, `CLAUDE.md`, `CHECKPOINT.md`, `docs/MASTER_HANDOFF_V1.md` (exact original), `docs/REQUIREMENTS.md`, `docs/ARCHITECTURE.md`, `docs/SCHEMAS.md`, `docs/RESEARCH_SEMANTICS.md`, `docs/WORKBENCH.md`, `docs/SECURITY_AND_LIMITS.md`, `docs/ADVANCED_ROADMAP.md`, `docs/QUALIFICATION_REPORT.md`, `docs/RELEASE_NOTES.md`, `docs/evidence/`, `docs/assets/`. Use actual package names as appropriate. Graphical README includes actual plots and real screenshots, architecture and data-flow diagrams, installation/quickstart, features, license, limits and evidence links. No fake CI badge or release claim. Preserve advanced roadmap verbatim or exact original handoff with indexed links.

## 10. Repository instruction templates

### AGENTS.md

```markdown
# AetherLab agent instructions
- Authoritative scope: docs/MASTER_HANDOFF_V1.md, A–F first, G–L only by explicit approval.
- Inspect repository and actual branch; preserve scientific evidence, history, and other repositories.
- Core-code-first: typed research objects, immutable identity, persistence, real functionality before UI.
- Standalone local-first CPU Python 3.11/3.12 Windows/Ubuntu. No required other Aether applications.
- Imported content inert. No auto-execution, auto-install, network fetch, unsafe parsing or untrusted dynamic import.
- Artifact hash integrity is not scientific truth or independent replication. Preserve source, units, failures, negative evidence and exact revision links.
- Scoped tests and coherent commits during development. Full native matrix at F5/L5 only; repair actual failing gates.
- Keep CHECKPOINT.md and requirement/evidence ledger current with exact observed revisions and commands.
- No fabricated tests, screenshots, benchmarks, plugin execution or compliance. Mark genuine blockers.
- Do not merge main, tag, release, or start advanced work without explicit user approval.
```

### CLAUDE.md

```markdown
# AetherLab implementation and review
Read AGENTS.md, exact master handoff, CHECKPOINT.md and docs/REQUIREMENTS.md before work.
Review actual source and CI; distinguish verified evidence from design or imported assertions.
Challenge identity, lineage, transaction boundaries, schema migration, stale review, unit/axis mismatch, retry/duplicate identity and unsafe imported content. Use independent calculations and minimized counterexamples.
Do not replace a working core without a demonstrated defect or justified requirement. Do not close a package from tests alone when functionality is missing. Run only scoped tests until final qualification unless repairing an observed failing gate.
Preserve all original specs, source history, evidence and negative results. Never claim OS sandboxing or external adapter execution without actual evidence.
```

### Checkpoint template

```markdown
# Durable continuation checkpoint
Branch / main origin / head SHA:
Authoritative specification hash:
Verified packages and exact evidence IDs:
Implemented but unverified / blocked packages:
Actual tests / CI runs / commands / results:
Known scientific, persistence, interoperability and runtime limitations:
Last verified commit and any documentation-only descendants:
Next dependency-ready package and precise repair/implementation actions:
Advanced G–L status:
Merge / tag / release authorization: NONE unless explicit user instruction.
```

## 11. Starting invocation

Execute the attached AetherLab Master Implementation Handoff v1.0 end to end. Activate Trillion Protocol. Use UCS-Pro R7, Trillion Developer++, Algorithm Foundry, Cognitive Expansion Operator v2.0, OmO Controller, Aether Synthesis, Adversarial Reviewer, Assurance Kernel and any other relevant available skills. Do not claim unavailable tools ran.

Target repository: https://github.com/SaridakisStamatisChristos/AetherLab

Inspect actual repository, current branch, code, instructions and CI. Implement Campaigns A–F in full, all 30 subcampaigns A1–F5 in dependency order. Follow core-code-first philosophy and reuse mature libraries. Deliver a genuinely usable local-first, offline, CPU-capable unified scientific research workstation with native Windows/Ubuntu compatibility, SDK, CLI, editable research projects, immutable artifact catalog, provenance, research protocols, evidence comparison, claim review, inert capability discovery, reviewed reference activities, report assembly and portable research bundles.

AetherLab must remain independent of other Aether repositories. Do not duplicate scientific solvers, notebook kernels, experiment schedulers or workflow engines; A–F supports neutral exchange and inert capability discovery. Actual external adapters and delegated execution belong to G–L, only after explicit approval and observed compatible implementations. Imported files are inert, not authorized code. Preserve source bytes, exact identities, scientific metadata, provenance, failure and negative results, distinguish imported assertion from observed execution and hash verification from scientific reproduction. Never infer scientific truth or independent replication from matching hashes.

Work autonomously; implement missing functions rather than merely tests, run scoped CI during development, repair observed failures and commit verified increments with durable checkpoints. Full native release qualification at F5, each of 30 mandatory packages mapped to actual implementation and evidence. Include graphical README with actual scientific outputs and interface screenshots, architecture, suitable license/notices, reproducible examples, raw benchmark evidence and exact-revision report. Preserve full master specification and 30 advanced packages in repository. Do not start G–L, merge main, tag or release without explicit approval. Never claim unavailable plugin execution or unobserved evidence. Continue through dependency-ready work; record genuine blockers rather than inventing completion.

## 12. Specification provenance and current status

This handoff continues the Wave IV product boundaries established in the AetherMesh, AetherData, AetherExperiment, AetherNotebook and AetherWorkflow handoffs. In particular AetherWorkflow's explicit ownership of DAG compilation and execution and AetherNotebook's ownership of approved Python kernel execution constrain AetherLab. Integration compatibility has not been tested against live repositories in this specification task. Architectural choices, limits, numerical activity subset and standards mapping roadmap are proposed defaults, subject to actual implementation verification. No repository inspection, commit, dependency installation, CI execution, scientific workstation implementation, or real cross-tool integration is claimed by this document. The document is a developer contract, not evidence that A–F or G–L is implemented.
