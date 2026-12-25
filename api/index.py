"""Expose the existing API through a file-based Vercel function."""
from urllib.parse import parse_qsl, urlencode

from backend.main import app as backend_app


async def app(scope, receive, send):
    # Rewrites pass the original API path in a query parameter. Restore it for
    # FastAPI's router while retaining the backend's existing host restrictions.
    if scope["type"] in ("http", "websocket"):
        query = parse_qsl(scope.get("query_string", b"").decode("latin-1"), keep_blank_values=True)
        route = next((value for key, value in query if key == "__bf_route"), None)
        if route is not None:
            scope = dict(scope)
            scope["path"] = "/api/" + route.lstrip("/")
            scope["raw_path"] = scope["path"].encode("utf-8")
            scope["query_string"] = urlencode([(k, v) for k, v in query if k != "__bf_route"]).encode("ascii")
    await backend_app(scope, receive, send)
