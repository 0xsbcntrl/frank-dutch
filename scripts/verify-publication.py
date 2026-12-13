#!/usr/bin/env python3
"""Verify the FD-18 file bytes before upload and, optionally, at the Pages URL."""

import argparse
from hashlib import sha256
from pathlib import Path
from urllib.parse import quote
from urllib.request import HTTPRedirectHandler, build_opener


APPROVED = '4a04ebb372a1f31b0391222fef9d7f2007b73780e603ee4295e4709200c83078'
PUBLIC = 'https://0xsbcntrl.github.io/frank-dutch/'
PREVIEW = 'http://127.0.0.1:8416/frank-dutch/'


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def digest(data):
    return sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('site', type=Path, help='fresh build or extracted FD-18 ZIP')
    parser.add_argument('--url', choices=(PUBLIC, PREVIEW), help='also verify the HTTP response bytes')
    args = parser.parse_args()

    # FD-18 ordered path components, not whole strings (vocabulary/ before vocabulary.*).
    paths = sorted(p.relative_to(args.site).parts for p in args.site.rglob('*') if p.is_file())
    files = [('/'.join(parts), digest(args.site.joinpath(*parts).read_bytes())) for parts in paths]
    manifest = ''.join(f'{checksum}  ./{name}\n' for name, checksum in files)
    actual = digest(manifest.encode('utf-8'))
    if actual != APPROVED:
        parser.exit(1, f'Candidate differs from FD-18: expected {APPROVED}, got {actual}\n')
    print(f'FD-18 candidate: {len(files)} files, manifest SHA-256 {actual}', flush=True)

    if args.url:
        opener = build_opener(NoRedirect())
        for name, checksum in files:
            # Fetch the URL a reader uses, not /index.html behind a directory route.
            route = name.removesuffix('index.html') if name == 'index.html' or name.endswith('/index.html') else name
            url = args.url + quote(route)
            try:
                with opener.open(url, timeout=20) as response:
                    if response.status != 200 or digest(response.read()) != checksum:
                        parser.exit(1, f'{url}: response differs from the approved file {name}\n')
            except OSError as error:
                parser.exit(1, f'{url}: {error}\n')
        print(f'{args.url}: all {len(files)} approved files served unchanged without HTTP redirects.')


if __name__ == '__main__':
    main()
