#!/usr/bin/env python3
"""Serve a built FD-16 artifact at its loopback-only project URL."""

import argparse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit


PREFIX = '/frank-dutch/'


class PreviewHandler(SimpleHTTPRequestHandler):
    def send_head(self):
        path = urlsplit(self.path).path
        if path.startswith(PREFIX):
            target = Path(self.translate_path(self.path[len(PREFIX) - 1:]))
            if target.is_dir() and not path.endswith('/'):
                self.send_response(301)
                self.send_header('Location', path + '/')
                self.send_header('Content-Length', '0')
                self.end_headers()
                return None
            if target.is_file() or (target / 'index.html').is_file():
                self.path = self.path[len(PREFIX) - 1:]
                return super().send_head()
        self.send_response(404)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.end_headers()
        return (Path(self.directory) / '404.html').open('rb')

    def list_directory(self, path):
        self.send_error(404)
        return None


class PreviewServer(ThreadingHTTPServer):
    request_queue_size = 64


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    root = args.directory.resolve()
    if not all((root / name).is_file() for name in ('index.html', '404.html')):
        parser.error('expected a Hugo output directory with index.html and 404.html')
    with PreviewServer(('127.0.0.1', 8416), lambda *a, **kw: PreviewHandler(*a, directory=root, **kw)) as server:
        print(f'Preview: http://127.0.0.1:8416{PREFIX}', flush=True)
        server.serve_forever()


if __name__ == '__main__':
    main()
