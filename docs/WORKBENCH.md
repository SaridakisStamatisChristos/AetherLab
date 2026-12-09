# Local workbench

Run `aetherlab --workspace research-lab serve`. Open the printed loopback address. The server binds to 127.0.0.1 and validates Host, Origin and per-session token. Browser requests use packaged resources only. Workspace access is serialized; a reviewed worker can run asynchronously and be cancelled. There is one reference worker per session. This is a local application trust boundary, not OS-level isolation. Full UI, native browser and adversarial qualification remain pending.
