"""Local review with authorized data. Never write those inputs into the site."""
import argparse
import hashlib
import io
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import webbrowser

root = Path(__file__).resolve().parent.parent
site = root / "_site"
review = root / ".quarto/atlas-review.html"
manifest = json.loads((root / "release/release_manifest.json").read_text())
audit = json.loads((root / "release/RELEASE_AUDIT.json").read_text())
page = "/" + str(Path(manifest["notebook"]).with_suffix(".html"))

def checked_inputs(folder):
    base = folder.resolve(strict=True)
    if base.is_relative_to(root):
        raise SystemExit("Keep review data outside the repository.")
    files = {}
    for rel, expected in audit["private_sha256"].items():
        source = (base / rel).resolve()
        if not source.is_relative_to(base) or not source.is_file():
            raise SystemExit(f"Missing or unsafe review input: {rel}")
        content = source.read_bytes()
        if hashlib.sha256(content).hexdigest() != expected:
            raise SystemExit(f"Different data edition: {rel}")
        files["/" + rel] = content
    return files

class Review(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(site), **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("X-Frame-Options", "DENY")
        super().end_headers()

    def send_head(self):
        host = self.headers.get("Host")
        hosts = {f"{name}:{self.server.server_port}" for name in ("localhost", "127.0.0.1")}
        if (host not in hosts or self.headers.get("Origin", "http://" + host) != "http://" + host
                or self.headers.get("Sec-Fetch-Site", "none") not in {"same-origin", "none"}):
            return self.send_error(403)
        path = urlsplit(self.path).path
        if path == "/":
            self.send_response(302)
            self.send_header("Location", page)
            self.end_headers()
            return None
        if path in self.server.memory:
            body = self.server.memory[path]
            self.send_response(200)
            self.send_header("Content-Type", self.guess_type(path))
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            return io.BytesIO(body)
        target = Path(self.translate_path(self.path)).resolve()
        if not target.is_relative_to(site) or not target.is_file():
            return self.send_error(404)
        return super().send_head()

if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path, help="Authorized folder containing data/ outside the repository")
    cli.add_argument("--port", type=int, default=0)
    cli.add_argument("--open", action="store_true")
    opts = cli.parse_args()
    if not review.is_file() or not (site / "index.html").is_file():
        raise SystemExit("Run quarto render first.")
    memory = checked_inputs(opts.folder)
    memory[page] = review.read_bytes()
    with ThreadingHTTPServer(("127.0.0.1", opts.port), Review) as server:
        server.memory = memory
        url = f"http://127.0.0.1:{server.server_port}{page}"
        print(url, flush=True)
        if opts.open:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
