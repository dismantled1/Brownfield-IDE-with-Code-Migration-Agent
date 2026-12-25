import json
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("hosted_ai", Path(__file__).resolve().parents[1] / "api" / "hosted_ai.py")
hosted = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hosted)


def test_chat_redacts_secrets_and_uses_context(monkeypatch):
    calls = []
    monkeypatch.setattr(hosted, "groq", lambda messages, *a: calls.append(messages) or "Answer")
    result = hosted.process({"mode": "chat", "messages": [{"role": "user", "content": "Explain"}],
                             "files": [{"path": "app.py", "content": "print(1)"},
                                       {"path": ".env", "content": "secret"}]})
    assert result["answer"] == "Answer"
    assert "app.py" in str(calls) and ".env" not in str(calls)


def test_agent_proposes_safe_changes(monkeypatch):
    response = {"understanding": "Update value", "changes": [
        {"path": "app.py", "change_type": "modify", "content": "x = 2\n"},
        {"path": "../outside.py", "change_type": "create", "content": "pass"}]}
    monkeypatch.setattr(hosted, "groq", lambda *a: json.dumps(response))
    result = hosted.process({"mode": "develop", "request": "Update value",
                             "files": [{"path": "app.py", "content": "x = 1\n"}]})
    assert len(result["patches"]) == 1
    assert result["patches"][0]["before"] == "x = 1\n"
    assert result["next_phase"]["ready_for_validation"]


def test_agent_blocks_invalid_syntax_and_unseen_modifications(monkeypatch):
    response = {"changes": [{"path": "app.py", "change_type": "modify", "content": "def ("},
                            {"path": "other.py", "change_type": "modify", "content": "pass"}]}
    monkeypatch.setattr(hosted, "groq", lambda *a: json.dumps(response))
    result = hosted.process({"mode": "develop", "request": "Fix",
                             "files": [{"path": "app.py", "content": "pass\n"}]})
    assert len(result["patches"]) == 1
    assert not result["next_phase"]["ready_for_validation"]


def test_paths_and_rate_limits(monkeypatch):
    for path in ["../x", "/etc/passwd", "C:/x", ".env", "src/secret.py"]:
        assert not hosted.safe_path(path)
    assert hosted.safe_path("src/app.py")
    monkeypatch.setattr(hosted, "_requests", hosted.OrderedDict())
    monkeypatch.setattr(hosted, "_global_requests", hosted.deque())
    assert all(hosted.permitted("client") for _ in range(8))
    assert not hosted.permitted("client")
