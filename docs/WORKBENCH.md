# Local workbench

Run `aetherlab --workspace research-lab serve`. Open the printed loopback address. Select or create a project, import local files explicitly, inspect original identity and previews, freeze protocol revisions, edit metadata, connect provenance, review claims, explicitly run built-in reference activities, compare artifacts, register inert capability descriptors, and build reports or portable bundles. The gallery loads 18 synthetic editable examples without executing them. Native workspace backup/restore is documented in the CLI.

The server binds to 127.0.0.1 and validates Host, Origin and per-session token. Browser resources are local. Workspace access is serialized; one reviewed worker can run asynchronously and be cancelled. This is a local application trust boundary, not OS-level isolation. Full native and adversarial qualification remain pending.
