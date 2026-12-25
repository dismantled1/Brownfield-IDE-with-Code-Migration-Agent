from pathlib import Path
import pytest

from backend.services import file_service
from backend.services import terminal_service
from backend.services.source_update_service import SourceUpdateEngine
from backend.services.validation_service import ValidationEngine


def test_terminal_spawn_failure_is_reported(monkeypatch, tmp_path):
    class BrokenPty:
        @staticmethod
        def spawn(*args, **kwargs):
            raise OSError("unavailable")

    monkeypatch.setattr(terminal_service, "_HAS_WINPTY", True)
    monkeypatch.setattr(terminal_service, "_PtyProcess", BrokenPty, raising=False)
    monkeypatch.setattr(terminal_service, "_shell_command", lambda: ["shell"])
    session = terminal_service.TerminalSession("test", str(tmp_path))
    with pytest.raises(RuntimeError, match="interactive terminal"):
        session.start()


def test_terminal_manager_does_not_keep_failed_sessions(monkeypatch, tmp_path):
    def fail(self):
        raise RuntimeError("unavailable")

    monkeypatch.setattr(terminal_service.TerminalSession, "start", fail)
    manager = terminal_service.TerminalManager()
    with pytest.raises(RuntimeError):
        manager.create_session(str(tmp_path))
    assert manager.list_sessions() == []


def test_file_operations_protect_workspace_root_and_escape(tmp_path):
    with pytest.raises(ValueError):
        file_service.delete_item(str(tmp_path), ".")
    with pytest.raises(ValueError):
        file_service.rename_item(str(tmp_path), ".", "renamed")
    with pytest.raises(ValueError):
        file_service._validate_path(str(tmp_path), "../outside")


def test_validation_runs_proposed_changes_in_copy(tmp_path):
    (tmp_path / "value.py").write_text("VALUE = 1\n", encoding="utf-8")
    (tmp_path / "test_value.py").write_text(
        "from value import VALUE\ndef test_value():\n    assert VALUE == 2\n", encoding="utf-8")
    engine = ValidationEngine()
    engine.project_path = str(tmp_path)
    report = engine._run_tests([{"path": "value.py", "change_type": "modify", "after": "VALUE = 2\n"}])
    assert report["status"] == "PASSED", report
    assert (tmp_path / "value.py").read_text(encoding="utf-8") == "VALUE = 1\n"


def test_source_preflight_rejects_escape_and_drift(tmp_path):
    (tmp_path / "a.py").write_text("changed", encoding="utf-8")
    engine = SourceUpdateEngine()
    problems = engine._verify_disk_state(tmp_path, [
        {"path": "../outside.py", "change_type": "create"},
        {"path": "a.py", "change_type": "delete", "before": "original"},
        {"path": "a.py", "change_type": "rename", "new_path": "../outside.py"},
    ])
    assert len(problems) == 3

def test_search_skips_local_environments(tmp_path):
    hidden = tmp_path / ".venv-ui"
    hidden.mkdir()
    (hidden / "needle.py").write_text("pass", encoding="utf-8")
    (tmp_path / "needle.txt").write_text("hello", encoding="utf-8")
    results = file_service.search_files(str(tmp_path), "needle")
    assert [item.name for item in results] == ["needle.txt"]


def test_undo_does_not_overwrite_later_edits(monkeypatch, tmp_path):
    from backend.services import source_update_service as source
    backup_root = tmp_path / "backups"
    backup = backup_root / "operation"
    backup.mkdir(parents=True)
    (backup / "a.py").write_text("original", encoding="utf-8")
    target = tmp_path / "a.py"
    target.write_text("later edit", encoding="utf-8")
    monkeypatch.setattr(source, "_BACKUP_ROOT", backup_root)
    engine = SourceUpdateEngine()
    engine.project_path = str(tmp_path)
    result = engine._undo_operation({
        "operation_id": "operation", "backup_dir": str(backup),
        "changes": [{"path": "a.py", "change_type": "modify", "result_hash": "old-hash"}],
    })
    assert result["status"] == "FAILED"
    assert target.read_text(encoding="utf-8") == "later edit"

def test_demo_is_separate_and_preserves_edits(monkeypatch, tmp_path):
    from backend.services import demo_service
    monkeypatch.setattr(demo_service, "DEMO_BASE", tmp_path)
    collision = tmp_path / "Inventory Demo"
    collision.mkdir()
    (collision / "keep.txt").write_text("existing", encoding="utf-8")
    project = demo_service.get_demo_project()
    assert project == tmp_path / "Inventory Demo 2"
    assert project != demo_service.TEMPLATE
    assert (project / "inventory.py").is_file()
    (project / "inventory.py").write_text("my edit", encoding="utf-8")
    assert demo_service.get_demo_project() == project
    assert (project / "inventory.py").read_text(encoding="utf-8") == "my edit"
    assert (collision / "keep.txt").read_text(encoding="utf-8") == "existing"
