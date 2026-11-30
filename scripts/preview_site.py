"""Build and open a private local preview using only Python's standard library."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import runpy
import webbrowser

ROOT = Path(__file__).resolve().parents[1]


def main():
    runpy.run_path(str(ROOT / "scripts/build_site.py"), run_name="__main__")
    handler = partial(SimpleHTTPRequestHandler, directory=str(ROOT))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        url = f"http://127.0.0.1:{server.server_port}/index.html"
        print(f"\nWebsite preview: {url}", flush=True)
        print("Keep this window open while previewing. Close it to stop.\n", flush=True)
        webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
