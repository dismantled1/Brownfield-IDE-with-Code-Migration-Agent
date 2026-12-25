"""Create an independent, editable working copy of the bundled demo."""
import shutil
import tempfile
import threading
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parents[2] / "examples" / "inventory-demo"
DEMO_BASE = Path.home() / "brownfield-projects"
MARKER = ".brownfield-inventory-demo"
_lock = threading.Lock()


def get_demo_project() -> Path:
    """Reuse the user's demo copy without overwriting their changes."""
    with _lock:
        DEMO_BASE.mkdir(parents=True, exist_ok=True)
        for number in range(1, 1000):
            name = "Inventory Demo" if number == 1 else f"Inventory Demo {number}"
            target = DEMO_BASE / name
            if target.is_symlink():
                continue
            if target.exists():
                if target.is_dir() and (target / MARKER).is_file():
                    return target.resolve()
                continue
            with tempfile.TemporaryDirectory(prefix=".demo-", dir=DEMO_BASE) as temp:
                staged = Path(temp) / name
                shutil.copytree(TEMPLATE, staged, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
                (staged / MARKER).write_text("inventory-demo-v1\n", encoding="utf-8")
                staged.rename(target)
            return target.resolve()
    raise RuntimeError("Could not find an available demo project folder.")
