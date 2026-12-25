# Hosted browser workspaces

On non-loopback hosts, folder and ZIP imports and the inventory demo use browser
IndexedDB. Files stay on the device, and the editor supports creating, renaming,
deleting and saving files. Use **Export ZIP** to download a backup. Clearing site
data removes browser workspaces.

Browser imports are limited to 64 MB and 10,000 entries. The terminal, AI,
analysis and migration workflows require the local backend. Run `start.bat` on
Windows for the full IDE. Browser mode can be tested locally with
`http://127.0.0.1:8766/?workspace=browser`.

After changing the inventory template, run `python scripts/build_demo_data.py`
and `python scripts/version_assets.py` to refresh the bundled demo.
