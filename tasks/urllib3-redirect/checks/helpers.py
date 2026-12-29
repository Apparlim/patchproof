"""Two local servers. The first redirects to the second, which records what it was sent."""

import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer


def _serve(handler):
    server = HTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


@contextmanager
def redirecting_servers(same_host=False):
    received = {}

    class Target(BaseHTTPRequestHandler):
        def do_GET(self):
            received.update({k.lower(): v for k, v in self.headers.items()})
            self.send_response(200)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *args):
            pass

    target = _serve(Target)

    class Origin(Target):
        def do_GET(self):
            if self.path == "/final":
                return super().do_GET()
            self.send_response(302)
            self.send_header("Location", "/final" if same_host else f"http://127.0.0.1:{target.server_port}/")
            self.send_header("Content-Length", "0")
            self.end_headers()

    origin = _serve(Origin)
    try:
        yield f"http://127.0.0.1:{origin.server_port}/start", received
    finally:
        for server in (origin, target):
            server.shutdown()
            server.server_close()


def headers_after_redirect(headers, same_host=False):
    import urllib3

    with redirecting_servers(same_host) as (url, received):
        response = urllib3.PoolManager().request("GET", url, headers=headers)
        assert response.status == 200
    return received
