import io
import zipfile
from types import SimpleNamespace

import pytest

from backend.services.migration_agent_service import MigrationAgentService, MigrationAgentError
from backend.services.search_service import SearchService
from backend.services.analysis_service import analysis_manager


def test_migration_download_scopes_and_traversal():
    service = MigrationAgentService()
    service.session_id = "abc123"
    for path, status in [("src/a.py", "new"), ("src/b.py", "modified"),
                         ("src-other/c.py", "new"), ("../secret", "new"), ("bad.py", "failed")]:
        service._order.append(path)
        service._files[path] = SimpleNamespace(generated_path=path, status=status, generated_content="pass")
    data, _, count = service.download_zip("folder", "src")
    assert count == 2
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert archive.namelist() == ["src/a.py", "src/b.py"]
    data, _, count = service.download_zip("file", "src/a.py")
    assert count == 1
    with pytest.raises(MigrationAgentError):
        service.download_zip("folder", "../")
    with pytest.raises(MigrationAgentError):
        service.download_zip("file", "missing.py")
    assert service.download_info()["file_count"] == 3


def test_search_indexes_the_requested_workspace(monkeypatch, tmp_path):
    first, second = tmp_path / "first", tmp_path / "second"
    first.mkdir()
    second.mkdir()
    (first / "alpha.py").write_text("def alpha():\n    return 1\n", encoding="utf-8")
    (second / "beta.py").write_text("def beta():\n    return 2\n", encoding="utf-8")
    monkeypatch.setattr(analysis_manager, "project_path", str(first))
    monkeypatch.setattr(analysis_manager, "status", "completed")
    monkeypatch.setattr(analysis_manager, "files", {"alpha.py": {"path": "alpha.py"}})
    service = SearchService()
    service.ensure_indexed(str(first))
    assert "alpha.py" in service.files
    service.ensure_indexed(str(second))
    assert "beta.py" in service.files and "alpha.py" not in service.files
    assert "alpha.py" in analysis_manager.files


def test_python_fence_cleanup_only_returns_valid_repair():
    clean = MigrationAgentService._verify_and_autofix_syntax
    assert clean("```python\nx = 1\n```", "python") == "x = 1\n"
    assert clean("x = 1\n```\ny = 2", "python") == "x = 1\ny = 2\n"
    assert "broken =" in clean("broken =", "python")
