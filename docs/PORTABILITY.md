# Offline portability

Explicit CSV normalization produces typed Arrow IPC, retaining exact original bytes and observed normalization lineage. Use `aetherlab call normalize_csv args.json` with project, id and strict table spec. The canonical Arrow export preserves int64, decimals, nulls and text; no spreadsheet-safe view is implied. Original CSV is unchanged and may contain formulas; open untrusted CSV as data, not spreadsheet commands.

Acquire wheels on each target platform: `python -m pip wheel --no-deps -w dist .`, then `python -m pip download --only-binary=:all: -c constraints.txt -d wheelhouse dist/aetherlab-0.1.0-py3-none-any.whl`. Copy the project wheel into wheelhouse. In a clean environment: `python -m pip install --no-index --find-links wheelhouse -c constraints.txt aetherlab`; `python -m pip check`; `aetherlab doctor`. Browser runtime acquisition is a separate setup step. Offline runtime is not an OS air-gap claim.
