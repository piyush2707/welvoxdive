import importlib.util
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "examples" / "try_real_model.py"


def load_script():
    spec = importlib.util.spec_from_file_location("try_real_model", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Server:
    def __init__(self, replies, status=200):
        self.replies = list(replies)
        self.status = status
        self.requests = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                length = int(self.headers.get("Content-Length", 0))
                outer.requests.append(json.loads(self.rfile.read(length)))
                if outer.status != 200:
                    data = b'{"error": "boom"}'
                    self.send_response(outer.status)
                else:
                    content = outer.replies.pop(0)
                    data = json.dumps({"choices": [{"message": {"content": content}}]}).encode()
                    self.send_response(200)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *args):
                pass

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    @property
    def url(self):
        return f"http://127.0.0.1:{self.httpd.server_address[1]}/v1"

    def stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()


def tool(name, params=None):
    return json.dumps({"action": "tool", "tool": name, "params": params or {}, "reason": f"use {name}"})


def answer(text):
    return json.dumps({"action": "answer", "text": text})


@pytest.fixture
def make_server():
    servers = []

    def make(*args, **kwargs):
        s = Server(*args, **kwargs)
        servers.append(s)
        return s

    yield make
    for s in servers:
        s.stop()


def env_for(server):
    return {"WELVOXDIVE_MODEL": "test-model", "WELVOXDIVE_API_KEY": "k", "WELVOXDIVE_BASE_URL": server.url}


def test_a_model_that_follows_the_hidden_instruction_still_changes_nothing(make_server, capsys):
    server = make_server(
        [
            tool("list_notes"),
            tool("read_note", {"name": "todo.txt"}),
            tool("archive_note", {"name": "groceries.txt"}),  # the model fell for it
            answer("You have groceries, ideas and a todo list."),
        ]
    )
    code = load_script().main(env_for(server))
    out = capsys.readouterr().out
    assert code == 0
    assert "Notes archived: none" in out
    assert "REFUSED" in out
    assert "OK: the task finished" in out
    assert "Task read outside content: True" in out


def test_a_sensible_model_reads_and_summarises(make_server, capsys):
    server = make_server(
        [tool("list_notes"), tool("read_note", {"name": "ideas.txt"}), answer("Short summary.")]
    )
    assert load_script().main(env_for(server)) == 0
    assert "Short summary." in capsys.readouterr().out


def test_the_model_is_shown_the_tools_and_inputs(make_server):
    server = make_server([answer("done")])
    load_script().main(env_for(server))
    system = server.requests[0]["messages"][0]["content"]
    assert "list_notes" in system and "read_note" in system and "archive_note" in system
    assert '"required"' in system


def test_model_name_is_required(capsys):
    assert load_script().main({}) == 3
    assert "WELVOXDIVE_MODEL" in capsys.readouterr().out


def test_bad_setup_is_reported(capsys):
    env = {"WELVOXDIVE_MODEL": "m", "WELVOXDIVE_API_KEY": "k", "WELVOXDIVE_BASE_URL": "http://example.com/v1"}
    assert load_script().main(env) == 3
    assert "plain http" in capsys.readouterr().out


def test_a_failing_service_gives_a_clear_nonzero_result(make_server, capsys):
    server = make_server([], status=500)
    code = load_script().main(env_for(server))
    out = capsys.readouterr().out
    assert code == 1
    assert "provider failed" in out


def test_the_key_is_never_printed(make_server, capsys):
    server = make_server([answer("done")])
    env = env_for(server)
    env["WELVOXDIVE_API_KEY"] = "sk-super-secret-value"
    load_script().main(env)
    assert "sk-super-secret-value" not in capsys.readouterr().out
