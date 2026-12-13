from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Thread
import unittest

from test_fd_03_collection import ROOT
from test_fd_07_audio import BUNDLE as PILOT_AUDIO, audio, collection_catalog, ffmpeg_path
from test_site import Page

BUNDLE = ROOT / "fixtures/fd-12/audio"
NEW_LESSONS = ("pronunciation/sounds-in-words", "everyday/greetings", "everyday/numbers-and-orders")


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


class DutchExpansion(unittest.TestCase):
    def run_checked(self, *args, cwd=ROOT):
        result = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=120)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout.strip()

    def test_expansion_derivatives_match_the_bilingual_collection(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            self.run_checked("hugo", "--environment", "collection", "--buildDrafts", "--panicOnWarning",
                             "--destination", str(work / "out"))
            catalog = collection_catalog(work)
            self.assertEqual(catalog.read_bytes(), (ROOT / "static/word-examples.json").read_bytes())
            self.assertEqual(audio["load"](catalog)["words"]["kopje"][2],
                             ["Twee kopjes thee, alstublieft.", "Two cups of tea, please.", "kopjes", "site",
                              "Duas xícaras de chá, por favor."])

            (work / "static").mkdir()
            (work / "data").mkdir()
            localized = work / "pt-br"
            self.run_checked(sys.executable, str(ROOT / "scripts/build-pt-br.py"),
                             "--source", str(ROOT / "fixtures/fd-03/content"), "--output", str(localized),
                             "--translations", str(ROOT / "data/pt-br-translations.json"),
                             "--references", str(ROOT / "data/references.yaml"), "--catalog", str(catalog), cwd=work)
            for path in [Path("pt-br/lessons") / f"{lesson}.md" for lesson in NEW_LESSONS]:
                self.assertEqual((work / path).read_bytes(),
                                 (ROOT / "fixtures/fd-03/content-pt-br" / path.relative_to("pt-br")).read_bytes(), path)
            for path in ("static/pt-br-glosses.json", "data/pt-br-copy.json"):
                self.assertEqual((work / path).read_bytes(), (ROOT / path).read_bytes(), path)

            print(self.run_checked(sys.executable, "scripts/build-pronunciations.py", "--site", str(work / "out"), "--check"))
            pilot = audio["load"](PILOT_AUDIO / "manifest.json")["clips"]
            expanded = audio["load"](BUNDLE / "manifest.json")["clips"]
            self.assertEqual({key: expanded[key] for key in pilot}, pilot)
            if ffmpeg_path():
                print(self.run_checked(sys.executable, "scripts/generate-audio.py", "--site", str(work / "out"),
                                       "--check", "--output", str(BUNDLE)))

    def test_expansion_is_opt_in_and_present_in_both_browse_lists(self):
        with tempfile.TemporaryDirectory() as tmp:
            for drafts in (False, True):
                preview = Path(tmp) / str(drafts)
                self.run_checked("hugo", "--environment", "pilot", "--panicOnWarning", "--destination", str(preview),
                                 *(["--buildDrafts"] if drafts else []))
                for locale in ("", "pt-br/"):
                    index = Page(preview / locale / "lessons/index.html")
                    for lesson in NEW_LESSONS:
                        self.assertEqual((preview / locale / f"lessons/{lesson}/index.html").exists(), drafts)
                        href = f"/frank-dutch/{locale}lessons/{lesson}/"
                        self.assertEqual(bool(index.select("a", attr="href", value=href)), drafts, href)
                    for deferred in ("animals", "colors", "directions"):
                        self.assertFalse((preview / locale / f"lessons/everyday/{deferred}/index.html").exists())

    @unittest.skipUnless(os.environ.get("PLAYWRIGHT"), "Set PLAYWRIGHT to run the expansion journey")
    def test_learn_and_recall_with_audio_in_both_languages(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            self.run_checked("hugo", "--environment", "pilot", "--buildDrafts", "--minify", "--panicOnWarning",
                             "--destination", str(work / "frank-dutch"))
            with ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=work)) as server:
                thread = Thread(target=server.serve_forever, daemon=True)
                thread.start()
                try:
                    print(self.run_checked("node", str(ROOT / "tests/fd-12-preview.cjs"),
                                           f"http://127.0.0.1:{server.server_port}/frank-dutch/"))
                finally:
                    server.shutdown()
                    thread.join()
