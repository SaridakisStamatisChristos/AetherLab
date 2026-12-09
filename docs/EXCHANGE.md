# Neutral exchange

A project ZIP consists of canonical manifest.json, project.json and exact blobs/<sha256> members. Verification checks entry names, sizes, hashes and snapshot consistency without executing content. Import creates a new local project with explicit project revision, protocol and receipt maps; source run assertions remain imported-unverified. The origin record stores the exact source snapshot hash. Report bytes are immutable. Workspace backup separately preserves SQLite and settings.

## Standalone manifests

`aetherlab --workspace lab export PROJECT artifact ARTIFACT_ID artifact.json` emits artifact-ref/v1 including exact ref, metadata, size, receipts and current integrity. Use kind `original` for source bytes, `run` for research-run/v1 (importable as an external assertion), `claim` for claim/v1 with protocol/evidence/reviews, and `project` for project-exchange/v1 (ID argument ignored; use a placeholder `-`). Destination must not exist. The local browser exports equivalent canonical bytes directly from the service without JS number conversion. JSON and Arrow can be consumed independently of AetherLab.

Project revision snapshots freeze artifact IDs, protocol heads, research record IDs/statuses/digests and edge digests at explicit creation/edit/checkpoint. Historical revisions without captures are explicitly unavailable for research-state diff; no retroactive invented snapshot. Imported state maps local project/protocol IDs, retaining source record digests as historical fingerprints.
