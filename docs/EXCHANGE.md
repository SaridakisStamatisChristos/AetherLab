# Neutral exchange

Project exchange ZIP consists of canonical manifest.json, project.json and exact blobs/<sha256> members. No extraction to user paths. Verification checks entry names, sizes and hashes and validates the snapshot before import. Import creates a new local project with explicit revision mapping; source execution assertions are retained separately and never considered new local execution. Static reports are pinned artifact bytes. Backup is a separate archive with a consistent SQLite snapshot. Archive limits and full schema/semantic qualification remain pending.
