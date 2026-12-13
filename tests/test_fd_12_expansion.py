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

FD12_AUDIO = ROOT / "fixtures/fd-12/audio"
FD13_AUDIO = ROOT / "fixtures/fd-13/audio"
FD14_AUDIO = ROOT / "fixtures/fd-14/audio"
FD15 = ROOT / "fixtures/fd-15"
BUNDLE = FD15 / "audio"
STORY_EXPANSION = ("brabo-en-antigoon", "vrouwtje-van-stavoren")
EVERYDAY_EXPANSION = ("pronunciation/sounds-in-words", "everyday/greetings", "everyday/numbers-and-orders")
PLACES_EXPANSION = ("places/_index", "places/home", "places/neighborhood")
TRAVEL_EXPANSION = ("travel/_index", "travel/train-platform")


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


class PreviewServer(ThreadingHTTPServer):
    request_queue_size = 32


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
            pages = [f"lessons/{name}" for name in EVERYDAY_EXPANSION + PLACES_EXPANSION + TRAVEL_EXPANSION]
            pages += [f"stories/{name}" for name in STORY_EXPANSION]
            for page in pages:
                path = Path("pt-br") / f"{page}.md"
                self.assertEqual((work / path).read_bytes(),
                                 (ROOT / "fixtures/fd-03/content-pt-br" / path.relative_to("pt-br")).read_bytes(), path)
            for path in ("static/pt-br-glosses.json", "data/pt-br-copy.json"):
                self.assertEqual((work / path).read_bytes(), (ROOT / path).read_bytes(), path)

            print(self.run_checked(sys.executable, "scripts/build-pronunciations.py", "--site", str(work / "out"), "--check"))
            pilot = audio["load"](PILOT_AUDIO / "manifest.json")["clips"]
            fd12 = audio["load"](FD12_AUDIO / "manifest.json")["clips"]
            fd13 = audio["load"](FD13_AUDIO / "manifest.json")["clips"]
            fd14 = audio["load"](FD14_AUDIO / "manifest.json")["clips"]
            expanded = audio["load"](BUNDLE / "manifest.json")["clips"]
            self.assertEqual({key: fd12[key] for key in pilot}, pilot)
            self.assertEqual({key: fd13[key] for key in fd12}, fd12)
            self.assertEqual({key: fd14[key] for key in fd13}, fd13)
            self.assertEqual({key: expanded[key] for key in fd14}, fd14)
            if ffmpeg_path():
                print(self.run_checked(sys.executable, "scripts/generate-audio.py", "--site", str(work / "out"),
                                       "--check", "--output", str(BUNDLE)))
                combined = work / "passages"
                archives = ("--recordings", str(ROOT / "docs/adr/fd-02-elevenlabs/manifest.json"),
                            "--recordings", str(FD15 / "lines/manifest.json"))
                print(self.run_checked(sys.executable, "scripts/build-passages.py", "--site", str(work / "out"),
                                       "--output", str(combined), *archives))
                published = {p.name: p.read_bytes() for bundle in (PILOT_AUDIO, BUNDLE)
                             for p in (bundle / "passages").glob("*.mp3")}
                self.assertEqual({p.name: p.read_bytes() for p in combined.glob("*.mp3")}, published)

    def test_expansion_is_opt_in_and_present_in_both_browse_lists(self):
        with tempfile.TemporaryDirectory() as tmp:
            for drafts in (False, True):
                preview = Path(tmp) / str(drafts)
                self.run_checked("hugo", "--environment", "pilot", "--panicOnWarning", "--destination", str(preview),
                                 *(["--buildDrafts"] if drafts else []))
                for locale in ("", "pt-br/"):
                    index = Page(preview / locale / "lessons/index.html")
                    lessons = preview / locale / "lessons"
                    self.assertEqual((lessons / "places/index.html").exists(), drafts)
                    self.assertEqual((lessons / "travel/index.html").exists(), drafts)
                    for lesson in EVERYDAY_EXPANSION + PLACES_EXPANSION[1:] + TRAVEL_EXPANSION[1:]:
                        self.assertEqual((lessons / lesson / "index.html").exists(), drafts)
                        href = f"/frank-dutch/{locale}lessons/{lesson}/"
                        self.assertEqual(bool(index.select("a", attr="href", value=href)), drafts, href)
                    for deferred in ("everyday/animals", "everyday/colors", "everyday/directions",
                                     "travel/airport", "travel/metro", "travel/practice"):
                        self.assertFalse((lessons / deferred / "index.html").exists())
                    if drafts:
                        self.assertEqual({p.parent.name for p in (lessons / "places").glob("*/index.html")},
                                         {"home", "neighborhood"})
                        self.assertEqual({p.parent.name for p in (lessons / "travel").glob("*/index.html")},
                                         {"train-platform"})
                        for lesson in PLACES_EXPANSION[1:] + TRAVEL_EXPANSION[1:]:
                            page = Page(lessons / lesson / "index.html")
                            self.assertFalse(page.select("figure", attr="class", value="lesson-banner"))

    def test_story_groups_are_nonempty_ordered_and_localized(self):
        with tempfile.TemporaryDirectory() as tmp:
            for drafts in (False, True):
                preview = Path(tmp) / str(drafts)
                self.run_checked("hugo", "--environment", "pilot", "--panicOnWarning", "--destination", str(preview),
                                 *(["--buildDrafts"] if drafts else []))
                for locale in ("", "pt-br/"):
                    root = preview / locale
                    index = Page(root / "stories/index.html")
                    groups = index.select("section", attr="class", value="story-group")
                    self.assertEqual([g["id"] for g in groups], ["first-stories", "growing-readers"] if drafts else ["first-stories"])
                    stories = ("drie-biggetjes", *STORY_EXPANSION) if drafts else ("drie-biggetjes",)
                    self.assertEqual([a["href"] for a in index.select("a", attr="class", value="story-card")],
                                     [f"/frank-dutch/{locale}stories/{slug}/" for slug in stories])
                    for slug in STORY_EXPANSION:
                        self.assertEqual((root / "stories" / slug / "index.html").exists(), drafts)
                    for slug in stories:
                        page = Page(root / "stories" / slug / "index.html")
                        players = page.select("audio")
                        self.assertEqual(len(players), 2)
                        self.assertTrue(all((preview / p["src"].removeprefix("/frank-dutch/")).is_file() for p in players))

    @unittest.skipUnless(os.environ.get("PLAYWRIGHT"), "Set PLAYWRIGHT to run the expansion journey")
    def test_learn_and_recall_with_audio_in_both_languages(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            self.run_checked("hugo", "--environment", "pilot", "--buildDrafts", "--minify", "--panicOnWarning",
                             "--destination", str(work / "frank-dutch"))
            with PreviewServer(("127.0.0.1", 0), partial(QuietHandler, directory=work)) as server:
                thread = Thread(target=server.serve_forever, daemon=True)
                thread.start()
                try:
                    for suite in ("fd-12", "fd-13", "fd-14", "fd-15"):
                        with self.subTest(suite=suite):
                            print(self.run_checked("node", str(ROOT / f"tests/{suite}-preview.cjs"),
                                                   f"http://127.0.0.1:{server.server_port}/frank-dutch/"))
                finally:
                    server.shutdown()
                    thread.join()
