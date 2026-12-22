import threading
import urllib.error
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from welvoxdive.providers.http_security import (
    build_provider_opener,
)


@pytest.mark.parametrize(
    "redirect_code",
    [301, 302, 303, 307, 308],
)
def test_provider_opener_does_not_follow_http_redirects(
    redirect_code,
):
    received_paths = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            received_paths.append(self.path)

            if self.path == "/redirect":
                self.send_response(redirect_code)
                self.send_header("Location", "/target")
                self.end_headers()
                return

            self.send_response(200)
            self.end_headers()

        def log_message(self, format, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(
        target=server.serve_forever,
        daemon=True,
    )
    thread.start()

    try:
        url = (
            f"http://127.0.0.1:{server.server_port}/redirect"
        )
        opener = build_provider_opener(local=True)

        with pytest.raises(urllib.error.HTTPError) as captured:
            opener.open(url, timeout=5)

        assert captured.value.code == redirect_code
        assert received_paths == ["/redirect"]
        assert "/target" not in received_paths

    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
