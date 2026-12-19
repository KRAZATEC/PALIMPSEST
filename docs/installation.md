# Installation and verification

## Fresh install
Run from the project root on local disk. Use CPython 3.13 with SQLite FTS5 and Node 22.20 or compatible. The recorded build used the locked Windows dependencies. The SDK alone supports Python 3.11+. No GPU, model or API key is needed.

### Windows PowerShell
```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt ./sdk/python
npm.cmd ci --prefix frontend
npm.cmd run build --prefix frontend
.\.venv\Scripts\python.exe -m scripts.launch --demo
```
If you use uv, substitute `uv venv --python 3.13` and `uv pip install -r requirements.txt ./sdk/python` for the first two steps. The prepared workspace uses uv.

### POSIX
```sh
python3.13 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt ./sdk/python
npm ci --prefix frontend
npm run build --prefix frontend
python -m scripts.launch --demo
```

### Walk through an incident
1. Open Security Operations. Inspect the denied proposal and its signed manifest. Only a simulation exists.
2. In Memory Explorer choose the archive notice. Trace the dashed context edge to its summary. Select the original notice again and choose Recover.
3. Enter a reason and preview the two affected versions. Review the independent evidence. Confirm and commit the displayed digest. Any intervening audit event requires another preview.
4. Verify the chain in Audit Explorer. Inspect the independent Sunday schedule. For operational exclusion run the SDK demo in a **fresh** workspace as described below.
5. In Research Lab run the synthetic corpus. Select a category and export the report. The bounded run holds the writer lock for its duration.

## Persistent operation
Activate the virtual environment or use its Python executable explicitly. The server reads PAL_HOME from the environment, defaulting to .local. No automatic .env loading. Use the following commands instead of the disposable launcher.
```sh
python -m scripts.bootstrap init
python -m scripts.bootstrap issue ADMIN
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```
Initialization runs Alembic and creates the vault once. Use `python -m alembic -c backend/alembic.ini upgrade head` for schema migration alone. Avoid running init on an existing store. The API specification is at /openapi.json, with a generated copy in docs. A compiled console is served at / on the same port.

In a second PowerShell terminal on a fresh store, use a generated credential without typing it into history.
```powershell
$env:PAL_TOKEN = .\.venv\Scripts\python.exe -m scripts.bootstrap issue ADMIN
Invoke-RestMethod http://127.0.0.1:8000/api/v1/me -Headers @{Authorization="Bearer $env:PAL_TOKEN"}
.\.venv\Scripts\python.exe -m scripts.demo
Remove-Item Env:PAL_TOKEN
```
POSIX equivalent with the venv active is `PAL_TOKEN="$(python -m scripts.bootstrap issue ADMIN)" python -m scripts.demo`. Run the demo only on synthetic data. Its final step commits a scoped recovery.

## Verification and experiments
```sh
ruff check backend benchmark scripts tests sdk/python/palimpsest
mypy backend/app sdk/python/palimpsest
python -m pytest -q
npm test --prefix frontend
npm run build --prefix frontend
python -m benchmark.corpus
python -m benchmark.runner
python -m scripts.profile
```
Browser coverage uses headless Edge on Windows and Playwright's FFmpeg. Install with `python -m playwright install ffmpeg` if absent. To isolate browser downloads, set PLAYWRIGHT_BROWSERS_PATH to a private directory and PLAYWRIGHT_SKIP_BROWSER_GC to 1 before installing. On Linux install Chromium too and set PAL_BROWSER=chromium. Run `python -m scripts.record` to write a new release/demo.webm and screenshots. Convert using `ffmpeg -i release/demo.webm -c:v libx264 -pix_fmt yuv420p -movflags +faststart release/PALIMPSEST-demo.mp4` with a fresh output name. Extra report dependencies are separate in requirements-report.txt. Use `python -m scripts.report` after generating the measurements and screenshots.

This is single-workspace research software. See [security limits](../SECURITY.md) before use. Redistribution licensing remains with the project owner.
