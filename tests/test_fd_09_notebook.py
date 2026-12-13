import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from test_fd_07_audio import ROOT, stage_preview


@unittest.skipUnless(os.environ.get("PLAYWRIGHT"), "Set PLAYWRIGHT to run the Chromium preview")
class DutchNotebook(unittest.TestCase):
    def test_notebook_in_both_languages_and_across_tabs(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            result = stage_preview(work)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            result = subprocess.run(["node", str(ROOT / "tests/fd-09-preview.cjs"), str(work / "preview")],
                                    capture_output=True, text=True, timeout=90)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            print(result.stdout.strip())
