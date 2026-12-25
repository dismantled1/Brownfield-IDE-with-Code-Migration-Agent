# Hosted browser workspaces

On non-loopback hosts, folder and ZIP imports and the inventory demo use browser
IndexedDB. Files stay on the device, and the editor supports creating, renaming,
deleting and saving files. Use **Export ZIP** to download a backup. Clearing site
data removes browser workspaces.

Browser imports are limited to 64 MB and 10,000 entries. The hosted assistant
and development agent use the server-side Groq integration. Selected workspace
files and chat messages are sent to Groq to answer questions or propose edits.
Review proposals before applying them to the browser workspace. Python and JSON
syntax checks are available. The browser terminal runs Python in a dedicated
worker using bundled Pyodide. Type `help` for commands, including `python`,
`python file.py`, `python -c "print(1)"` and `python -m unittest`. Python
file changes are saved to the current browser workspace when a command finishes.
Use Ctrl+C to stop a running command. File deletions and empty directories
created by Python are not synced. OS commands, subprocesses, package installation
and interactive stdin are unavailable. Run only trusted Python code because
the runtime shares the website's browser origin. Full migration workflows
require the local backend. Run `start.bat` on Windows for the full IDE.
Browser mode can be tested locally with
`http://127.0.0.1:8766/?workspace=browser`.

For Vercel, set `GROQ_API_KEY` as a server-side environment variable and redeploy.
An optional `GROQ_MODEL` overrides the default model. Never commit the key.
The public endpoint has best-effort per-instance throttling. Configure Vercel
Firewall rate limits or deployment protection and Groq usage limits before
sharing the deployment publicly. Rotate any key previously shared publicly.

After changing the inventory template, run `python scripts/build_demo_data.py`
and `python scripts/version_assets.py` to refresh the bundled demo.
