import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from test_fd_03_collection import ROOT


@unittest.skipUnless(os.environ.get("PLAYWRIGHT"), "Set PLAYWRIGHT to run the Chromium preview")
class DutchHome(unittest.TestCase):
    def test_pilot_from_a_clean_prefixed_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            preview = Path(tmp) / "preview"
            build = subprocess.run(
                ["hugo", "--environment", "pilot", "--baseURL", "https://example.invalid/frank-dutch/",
                 "--minify", "--panicOnWarning", "--destination", str(preview)],
                cwd=ROOT, capture_output=True, text=True, timeout=120,
            )
            self.assertEqual(build.returncode, 0, build.stdout + build.stderr)
            result = subprocess.run(["node", str(ROOT / "tests/fd-10-preview.cjs"), str(preview)],
                                    capture_output=True, text=True, timeout=90)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            print(result.stdout.strip())
