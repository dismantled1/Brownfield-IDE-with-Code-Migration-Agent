"""Refresh content hashes on local frontend scripts and styles."""
import hashlib
import re
from pathlib import Path

root = Path(__file__).resolve().parents[1] / "frontend"
index = root / "index.html"
pattern = re.compile(r'((?:src|href)=")((?:js|css)/[^"?]+)(?:\?v=[^"]*)?(")')

def version(match):
    prefix, asset, suffix = match.groups()
    digest = hashlib.sha256((root / asset).read_bytes()).hexdigest()[:12]
    return f"{prefix}{asset}?v={digest}{suffix}"

index.write_text(pattern.sub(version, index.read_text(encoding="utf-8")), encoding="utf-8")
