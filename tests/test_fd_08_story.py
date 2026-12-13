import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_fd_03_collection import ROOT, build, stage, word_keys
from test_fd_05_pt_br import REFERENCE
from test_fd_07_audio import BUNDLE, audio, collection_catalog, ffmpeg_path, stage_preview
from test_site import Page

STORY = Path("stories/drie-biggetjes")
REVISION = Path("data/passage_audio.json")
PASSAGES = BUNDLE / "passages"
SCRIPTS = [
    "Drie biggetjes bouwen drie huizen.\nKijk, een huis van steen!\nDaar is de wolf.",
    "De wolf blaast twee huizen om.\nEén huis blijft staan.\nDe drie biggetjes zitten veilig in het huis.",
]
NAMES = ["17e44e6dd23a2ba16906.mp3", "262f3e6652da42a5f9e9.mp3"]


def assemble(work, output, *args):
    return subprocess.run([sys.executable, str(ROOT / "scripts/build-passages.py"), "--site", str(work / "out"),
                           "--output", str(output), *args], capture_output=True, text=True, timeout=30)


def story_page(out, locale=""):
    return Page(out / locale / STORY / "index.html")


class DutchStory(unittest.TestCase):
    def test_collection_keeps_the_story_and_localized_copy_in_sync(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            stage(work, "fixtures", "config", "data")
            result = build(work, "collection")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            for locale, house, pig, alt, last_translation in (
                ("", "house", "little pig", "Two houses have fallen down. All three pigs are at the window of the stone house.",
                 "The three little pigs are safe inside the house."),
                ("pt-br", "casa", "porquinho", "Duas casas caíram. Os três porquinhos estão na janela da casa de pedra.",
                 "Os três porquinhos estão a salvo dentro da casa."),
            ):
                out = work / "out"
                story = story_page(out, locale)
                players = story.select("audio")
                self.assertEqual([p["data-passage"] for p in players], SCRIPTS)
                self.assertEqual([p["data-passage-audio"] for p in players], [f"audio/passages/{name}" for name in NAMES])
                self.assertTrue(all("src" not in p for p in players))
                self.assertEqual(story.full_lines, "\n".join(SCRIPTS).splitlines())
                hints = [p for p in story.select("p") if "data-story-pronunciation" in p]
                self.assertEqual([p["data-story-pronunciation"] for p in hints], story.full_lines)
                self.assertTrue(all("hidden" in p for p in hints))
                self.assertTrue(all("open" not in element for element in story.select("details")))
                [image] = story.select("img", attr="alt", value=alt)
                self.assertTrue((out / image["src"].lstrip("/")).is_file())
                self.assertEqual(set(word_keys(story)), {("biggetjes", "biggetje", "little pig"), ("huizen", "huis", "house"),
                                 ("huis", "huis", "house"), ("wolf", "wolf", "wolf"), ("blaast", "omblazen", "blow down"),
                                 ("Eén", "één", "one")})
                self.assertTrue(all(w["data-gloss"] == house for w in story.words if w["data-word"] == "huis"))
                self.assertTrue(all(w["data-gloss"] == pig for w in story.words if w["data-word"] == "biggetje"))
                html = (out / locale / STORY / "index.html").read_text(encoding="utf-8")
                self.assertLess(html.index(last_translation), html.index('id="behind-the-story"'))
                self.assertTrue(story.select("a", attr="href", value=REFERENCE))
            self.assertFalse((work / "out/audio").exists())

    def test_passage_assembly_and_both_cache_invalidation_paths(self):
        if not ffmpeg_path():
            self.skipTest("Install the FD-02 dependencies for passage validation")
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            stage(work, "fixtures", "config", "data")
            result = build(work, "collection")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            output = work / "passages"
            result = assemble(work, output)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            for name, ids in zip(NAMES, (("s1-1", "s1-2", "s1-3"), ("s2-1-r3", "s2-2-r2", "s2-3"))):
                archive = ROOT / "docs/adr/fd-02-elevenlabs"
                approved = b"".join((archive / f"{sample}.mp3").read_bytes() for sample in ids)
                self.assertEqual((output / name).read_bytes(), approved)
                self.assertEqual((PASSAGES / name).read_bytes(), approved)
            result = assemble(work, output, "--check")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            (output / NAMES[0]).write_bytes((output / NAMES[1]).read_bytes())
            self.assertIn("does not match", assemble(work, output, "--check").stderr)

            revision = "test-voice-v2"
            (work / REVISION).write_text(json.dumps({"revision": revision}), encoding="utf-8")
            self.assertEqual(build(work, "collection").returncode, 0)
            updated = story_page(work / "out").select("audio")
            self.assertEqual([p["data-passage"] for p in updated], SCRIPTS)
            self.assertTrue(all(p["data-passage-audio"].rsplit("/", 1)[-1] != name for p, name in zip(updated, NAMES)))
            self.assertIn("not test-voice-v2", assemble(work, output, "--check").stderr)
            shutil.copytree(archive, work / "recordings")
            manifest_path = work / "recordings/manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["revision"] = revision
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            args = ("--recordings", str(manifest_path))
            self.assertIn("stale", assemble(work, output, "--check", *args).stderr)
            revised_output = work / "revised"
            self.assertEqual(assemble(work, revised_output, *args).returncode, 0)
            self.assertEqual({p.name for p in revised_output.iterdir()}, {Path(p["data-passage-audio"]).name for p in updated})

            for tree in ("content", "content-pt-br"):
                path = work / "fixtures/fd-03" / tree / STORY.with_suffix(".md")
                path.write_text(path.read_text(encoding="utf-8").replace("Daar is de", "Kijk daar is de"), encoding="utf-8")
            self.assertEqual(build(work, "collection").returncode, 0)
            changed = story_page(work / "out").select("audio")
            self.assertEqual(changed[1]["data-passage-audio"], updated[1]["data-passage-audio"])
            self.assertNotEqual(changed[0]["data-passage-audio"], updated[0]["data-passage-audio"])
            self.assertIn("No approved recordings for ['Kijk daar is de wolf.']", assemble(work, output, "--check", *args).stderr)

    def test_offline_audio_packs_reproduce_with_the_story_vocabulary(self):
        if not (ffmpeg := ffmpeg_path()):
            self.skipTest("Install the FD-02 dependencies for clip validation")
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            stage(work, "fixtures", "config", "data")
            result = build(work, "collection")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            plan = audio["clip_plan"](work / "out", collection_catalog(work), ROOT / "data/pronunciations.json")
            self.assertEqual(plan["words"]["Eén"], plan["words"]["één"])
            self.assertEqual(plan["words"]["biggetjes"], "biggetjes")
            self.assertEqual(audio["verify_bundle"](BUNDLE, plan, ffmpeg), 43)
            seed = audio["seed_recordings"](BUNDLE, ffmpeg)
            self.assertNotEqual(seed["biggetje"], seed["biggetjes"])
            # Keep the isolated numeral pinned to the audio approved by listening in FD-11.
            self.assertEqual(audio["digest"](seed[plan["words"]["Eén"]]),
                             "275c1bf5ee046b30e16d0f6610a4a94586a3f61ed34baa91e703b870323d2906")
            repacked = work / "repacked"
            audio["write_bundle"](repacked, plan, seed)
            for path in repacked.rglob("*"):
                if path.is_file():
                    self.assertEqual(path.read_bytes(), (BUNDLE / path.relative_to(repacked)).read_bytes())

    @unittest.skipUnless(os.environ.get("PLAYWRIGHT"), "Set PLAYWRIGHT to run the Chromium preview")
    def test_bilingual_story_in_the_browser(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            result = stage_preview(work)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            result = subprocess.run(["node", str(ROOT / "tests/fd-08-preview.cjs"), str(work / "preview")],
                                    capture_output=True, text=True, timeout=120)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            print(result.stdout.strip())
