"""Refresh the browser demo from the editable inventory template."""
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
template = root / "examples" / "inventory-demo"
files = {
    path.relative_to(template).as_posix(): path.read_text(encoding="utf-8-sig")
    for path in sorted(template.rglob("*"))
    if path.is_file() and "__pycache__" not in path.parts
}
output = "const BROWNFIELD_DEMO_FILES = " + json.dumps(files, ensure_ascii=True, indent=2) + ";\n"
(root / "frontend" / "js" / "demo_files.js").write_text(output, encoding="utf-8")
