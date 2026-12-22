"""Local-only web server for the reports and the tracker board. Started by tracking.serve().

Same as `python -m http.server`, with two differences:
- it tells the browser never to keep a copy, so a rebuilt page always shows what is true now (a cached tracker board
  once showed an application as drafted after it had been sent);
- it serves personal/output/ at / and personal/archive/ at /archive/, because the board links to the sent files. Nothing else
  (personal/documents/ holds transcripts) is reachable.
"""
import functools
import os
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer


class Handler(SimpleHTTPRequestHandler):
    archive = None

    def translate_path(self, path):
        translated = super().translate_path(path)
        root = os.path.realpath(self.directory)
        name = os.path.relpath(translated, root)
        if name == "archive" or name.startswith("archive" + os.sep):
            return os.path.join(self.archive, os.path.relpath(translated, os.path.join(root, "archive")))
        return translated

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


if __name__ == "__main__":
    port, folder, archive = int(sys.argv[1]), sys.argv[2], sys.argv[3]
    Handler.archive = os.path.realpath(archive)
    ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Handler, directory=folder)).serve_forever()
