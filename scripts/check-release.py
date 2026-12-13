#!/usr/bin/env python3
"""Check the actual Hugo output against the approved public file inventory."""

import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
INVENTORY = ROOT / "release-data/published-files.txt"
FINGERPRINT = re.compile(r"\.([0-9a-f]{64})(?=\.[a-z]+$)")
LEGACY = re.compile(
    r"[\u1100-\u11ff\u3130-\u318f\ua960-\ua97f\uac00-\ud7ff]"
    r"|\b(?:lang|hreflang)\s*=\s*[\"']?ko(?:-KR)?\b"
    r"|korean\.akitaonrails\.com|akitaonrails/frank-korean|frank-korean"
    r"|noto[-_ ]?sans[-_ ]?kr|\bhangul\b|GTM-W7CS7PFM|googletagmanager\.com",
    re.IGNORECASE,
)
TEXT = {".html", ".css", ".mjs", ".js", ".xml", ".json", ".svg", ".txt"}
PUBLISHED_DATA = (
    "word-examples.json", "pt-br-glosses.json", "audio/index.json", "audio/examples/index.json",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path, help="fresh Hugo destination directory")
    parser.add_argument("--print-inventory", action="store_true", help="export a proposed list for review")
    args = parser.parse_args()
    if not (args.site / "index.html").is_file():
        parser.error(f"not a built Hugo site: {args.site}")

    files = sorted(path for path in args.site.rglob("*") if path.is_file())
    names = Counter()
    errors = []
    for path in files:
        name = path.relative_to(args.site).as_posix()
        match = FINGERPRINT.search(name)
        key = FINGERPRINT.sub(".{sha256}", name)
        names[key] += 1
        data = path.read_bytes()
        if match and sha256(data).hexdigest() != match[1]:
            errors.append(f"wrong fingerprint: {name}")
        if path.suffix in TEXT and (marker := LEGACY.search(data.decode("utf-8"))):
            errors.append(f"legacy marker {marker[0]!r}: {name}")
        for source in PUBLISHED_DATA:
            stem, ext = source.rsplit(".", 1)
            if key == f"{stem}.{{sha256}}.{ext}" and data != (ROOT / 'release-data' / source).read_bytes():
                errors.append(f"does not match the reviewed release data: {name}")

    errors += [f"multiple copies: {name}" for name, count in sorted(names.items()) if count != 1]
    if not args.print_inventory:
        expected = set(INVENTORY.read_text(encoding="utf-8").splitlines())
        errors += [f"unauthorized public file: {name}" for name in sorted(names.keys() - expected)]
        errors += [f"missing public file: {name}" for name in sorted(expected - names.keys())]
    if errors:
        parser.exit(1, "\n".join(errors) + "\n")
    if args.print_inventory:
        print(*sorted(names), sep="\n")
    else:
        print(f"Verified {len(files)} public files: approved inventory, SHA-256 fingerprints and no legacy markers.")


if __name__ == "__main__":
    main()
