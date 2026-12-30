"""Live providers are tested against a small local server, so no key or internet is needed."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from .conftest import VALID, Browser
from .test_app import rows, text


@pytest.fixture
def ai_server():
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            self.server.seen = {
                "path": self.path, "headers": dict(self.headers.items()),
                "body": json.loads(self.rfile.read(int(self.headers["Content-Length"]))),
            }
            status, body = self.server.answer
            self.send_response(status)
            self.end_headers()
            self.wfile.write(body if isinstance(body, bytes) else json.dumps(body).encode())

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    server.url = f"http://127.0.0.1:{server.server_port}"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server
    server.shutdown()
    server.server_close()


def generate(app, data=None):
    Browser(app).post("/", VALID)
    page = "/admin/enquiries/1"
    return Browser(app).login().post(page + "/generate", data, page=page, follow_redirects=True)


def test_anthropic(make_app, ai_server):
    ai_server.answer = 200, {"content": [{"type": "thinking", "thinking": "x"}, {"type": "text", "text": "Hello Test, from Claude"}]}
    app = make_app(AI_PROVIDER="anthropic", AI_API_KEY="k", AI_MODEL="m", ANTHROPIC_URL=ai_server.url)
    generate(app)
    assert rows(app, "SELECT body, state, source FROM replies") == [("Hello Test, from Claude", "draft", "anthropic")]
    headers = {k.lower(): v for k, v in ai_server.seen["headers"].items()}
    assert headers["x-api-key"] == "k" and headers["anthropic-version"] == "2023-06-01"


def test_openai_compatible(make_app, ai_server):
    ai_server.answer = 200, {"choices": [{"message": {"content": "Hello Test, from the other API"}}]}
    app = make_app(AI_PROVIDER="openai_compatible", AI_API_KEY="k", AI_MODEL="m", AI_BASE_URL=ai_server.url + "/v1/")
    generate(app)
    assert rows(app, "SELECT body, source FROM replies") == [("Hello Test, from the other API", "openai_compatible")]
    assert ai_server.seen["path"] == "/v1/chat/completions"


@pytest.mark.parametrize("answer, message", [
    ((401, {}), "rejected the API key"),
    ((404, {}), "model or address"),
    ((429, {}), "rate limiting"),
    ((500, {}), "returned error 500"),
    ((200, b"<html>not json"), "unexpected format"),
    ((200, {"choices": []}), "unexpected format"),
    ((200, {"choices": [{"message": {"content": ""}}]}), "empty reply"),
])
def test_failures_are_explained_and_store_nothing(make_app, ai_server, answer, message):
    ai_server.answer = answer
    app = make_app(AI_PROVIDER="openai_compatible", AI_MODEL="m", AI_BASE_URL=ai_server.url)
    page = text(generate(app))
    assert message in page
    assert "Use a built-in template" in page
    assert rows(app, "SELECT * FROM replies") == []


def test_unreachable_service_can_fall_back_to_a_template(make_app):
    app = make_app(AI_PROVIDER="openai_compatible", AI_MODEL="m", AI_BASE_URL="http://127.0.0.1:9")
    assert "Couldn&#39;t reach the AI service" in text(generate(app)).replace("’", "&#39;")
    generate(app, {"use_template": "1"})
    assert rows(app, "SELECT source FROM replies") == [("mock",)]
