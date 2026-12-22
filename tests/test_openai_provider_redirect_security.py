import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from welvoxdive.providers.base import ProviderError
from welvoxdive.providers.openai_compatible import (
    OpenAICompatibleProvider,
)


@pytest.mark.parametrize(
    "redirect_code",
    [301, 302, 303, 307, 308],
)
def test_openai_provider_rejects_redirects(
    redirect_code,
):
    received_paths = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            received_paths.append(self.path)

            if self.path == "/v1/chat/completions":
                self.send_response(redirect_code)
                self.send_header(
                    "Location",
                    "/redirect-target",
                )
                self.end_headers()
                return

            self.send_response(200)
            self.end_headers()
            self.wfile.write(
                b'{"choices":[{"message":{"content":"unexpected"}}]}'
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
        provider = OpenAICompatibleProvider(
            base_url=f"http://127.0.0.1:{server.server_port}/v1",
            model="test-model",
            api_key="test-secret",
        )

        with pytest.raises(ProviderError) as captured:
            provider._chat(
                [{"role": "user", "content": "Hello"}]
            )

        assert captured.value.retryable is False
        assert received_paths == ["/v1/chat/completions"]
        assert "/redirect-target" not in received_paths
        assert "test-secret" not in str(captured.value)

    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
