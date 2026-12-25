import importlib.util
import json
import asyncio
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_vercel_uses_file_functions_and_pinned_python():
    config = json.loads((ROOT / "vercel.json").read_text())
    assert "builds" not in config
    assert config["outputDirectory"] == "frontend"
    assert config["rewrites"][0] == {"source": "/api/hosted-ai", "destination": "/api/hosted_ai"}
    assert (ROOT / ".python-version").read_text().strip() == "3.12"
    assert (ROOT / "api" / "hosted_ai.py").is_file()


def test_vercel_api_adapter_restores_path_and_keeps_host_guard():
    spec = importlib.util.spec_from_file_location("vercel_api", ROOT / "api" / "index.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    async def request(host):
        events = []
        scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
                 "method": "GET", "scheme": "http", "path": "/api/index",
                 "raw_path": b"/api/index", "query_string": b"__bf_route=health",
                 "headers": [(b"host", host)], "server": (host.decode(), 80),
                 "client": ("127.0.0.1", 1234), "root_path": ""}

        async def receive():
            return {"type": "http.request", "body": b"", "more_body": False}

        async def send(event):
            events.append(event)

        await module.app(scope, receive, send)
        return events

    response = asyncio.run(request(b"localhost"))
    assert response[0]["status"] == 200
    assert json.loads(b"".join(e.get("body", b"") for e in response))["status"] == "ok"
    assert asyncio.run(request(b"example.com"))[0]["status"] == 400
