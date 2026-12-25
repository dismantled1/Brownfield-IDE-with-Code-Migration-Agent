from types import SimpleNamespace

from backend.services import chat_service
from backend.services.agent_service import DevelopmentAgent


def test_context_uses_active_file_and_excludes_secrets(tmp_path):
    (tmp_path / "app.py").write_text("def greet():\n    return 'hello'\n", encoding="utf-8")
    (tmp_path / ".env").write_text("GROQ_API_KEY=private", encoding="utf-8")
    (tmp_path / "credentials.json").write_text('{"password":"private"}', encoding="utf-8")
    context = chat_service.workspace_context(str(tmp_path), "app.py", "explain greet")
    assert context["snippets"][0]["path"] == "app.py"
    assert ".env" not in str(context)
    assert "credentials.json" not in str(context)
    assert chat_service._safe_file(tmp_path.resolve(), "../outside.py") is None


def test_chat_passes_history_and_redacts_keys(monkeypatch, tmp_path):
    captured = {}

    def generate(prompt, system):
        captured.update(prompt=prompt, system=system)
        return SimpleNamespace(ok=True, text="A tailored answer.")

    provider = SimpleNamespace(key="groq", generate=generate)
    monkeypatch.setattr(chat_service, "get_active_provider", lambda: provider)
    messages = [
        {"role": "user", "content": "Explain simply"},
        {"role": "assistant", "content": "Sure"},
        {"role": "user", "content": "What about this file? gsk_" + "a" * 30},
    ]
    result = chat_service.answer_chat(messages, str(tmp_path), None, None)
    assert result["answer"] == "A tailored answer."
    assert "Explain simply" in captured["prompt"]
    assert "gsk_" + "a" * 30 not in captured["prompt"]
    assert "follow-ups" in captured["system"]


def test_agent_rejects_unseen_existing_file(tmp_path):
    (tmp_path / "app.py").write_text("print('hello')", encoding="utf-8")
    agent = DevelopmentAgent()
    agent.project_path = str(tmp_path)
    provider = SimpleNamespace(generate=lambda *a, **k: SimpleNamespace(
        ok=True, text='{"changes":[{"path":"app.py","change_type":"modify","content":"pass"}]}'
    ))
    import pytest
    with pytest.raises(RuntimeError, match="full content was unavailable"):
        agent._generate_with_llm(provider, "edit", "feature", "app", {"files": []})
