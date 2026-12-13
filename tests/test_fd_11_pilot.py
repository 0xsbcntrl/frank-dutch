import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from test_fd_03_collection import ROOT


@unittest.skipUnless(os.environ.get("PLAYWRIGHT"), "Set PLAYWRIGHT to run the pilot journey")
class DutchPilot(unittest.TestCase):
    def test_journey_from_clean_preview_in_both_languages(self):
        with tempfile.TemporaryDirectory() as tmp:
            preview = Path(tmp) / "preview"
            build = subprocess.run(
                ["hugo", "--environment", "pilot", "--baseURL", "https://example.invalid/frank-dutch/",
                 "--minify", "--panicOnWarning", "--destination", str(preview)],
                cwd=ROOT, capture_output=True, text=True, timeout=120,
            )
            self.assertEqual(build.returncode, 0, build.stdout + build.stderr)
            result = subprocess.run(["node", str(ROOT / "tests/fd-11-preview.cjs"), str(preview)],
                                    cwd=ROOT, capture_output=True, text=True, timeout=210)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            print(result.stdout.strip())
