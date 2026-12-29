"""Exercise the CLI with captured headers and bodies from a local HTTP server."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.request import urlopen
from test_export_filename import archive


class Response(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        plain = self.path == "/plain"
        fixed = self.path == "/fixed"
        body = b"id,text\n1,demo\n" if plain else archive().getvalue()
        self.send_response(200)
        self.send_header("Content-Type", "text/csv" if plain else "application/zip")
        self.send_header("Content-Disposition", 'attachment; filename="Demo component.' + ("zip" if fixed else "csv") + '"')
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 0), Response) as s, TemporaryDirectory() as tmp:
        worker = Thread(target=s.serve_forever, daemon=True)
        worker.start()
        try:
            root = Path(tmp)
            for route, expected in (("/wrong", 1), ("/fixed", 0), ("/plain", 0)):
                with urlopen(f"http://127.0.0.1:{s.server_port}{route}", timeout=3) as r:
                    (root / "headers").write_bytes(r.headers.as_bytes())
                    (root / "body").write_bytes(r.read())
                cmd = [sys.executable, str(Path(__file__).with_name("export_filename.py")), str(root / "headers"), str(root / "body")]
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
                assert result.returncode == expected, (route, result.stderr, result.stdout)
                print(f"{route}: exit {result.returncode}, {(result.stdout or result.stderr).strip()}")
        finally:
            s.shutdown()
            worker.join(timeout=2)
