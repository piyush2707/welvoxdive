import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from welvoxdive.providers.base import ProviderError
from welvoxdive.providers.anthropic import AnthropicProvider


@pytest.mark.parametrize(
    "redirect_code",
    [301, 302, 303, 307, 308],
)
def test_anthropic_provider_rejects_redirects(redirect_code):
    received_paths = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            received_paths.append(self.path)

            if self.path == "/v1/messages":
                self.send_response(redirect_code)
                self.send_header("Location", "/redirect-target")
                self.end_headers()
                return

            self.send_response(200)
            self.end_headers()
            self.wfile.write(
                b'{"content":[{"type":"text","text":"unexpected"}]}'
            )

        def log_message(self, format, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(
        target=server.serve_forever,
        daemon=True,
    )
    thread.start()

    try:
        provider = AnthropicProvider(
            model="claude-test",
            api_key="test-secret",
        )

        # Local HTTP is used only to test redirect handling.
        provider._url = (
            f"http://127.0.0.1:{server.server_port}/v1/messages"
        )

        with pytest.raises(ProviderError) as captured:
            provider._chat("system", [])

        assert captured.value.retryable is False
        assert received_paths == ["/v1/messages"]
        assert "/redirect-target" not in received_paths
        assert "test-secret" not in str(captured.value)

    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
