import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

from test_fd_03_collection import ROOT, LESSON, build, stage

BUNDLE = ROOT / "fixtures/fd-08/audio"

with patch.object(sys, "path", [str(ROOT / "scripts"), *sys.path]):
    audio = runpy.run_path(str(ROOT / "scripts/generate-audio.py"))


def ffmpeg_path():
    try:
        from imageio_ffmpeg import get_ffmpeg_exe
        return get_ffmpeg_exe()
    except ImportError:
        return shutil.which("ffmpeg")


def collection_catalog(work):
    catalog = work / "catalog.json"
    subprocess.run([sys.executable, str(ROOT / "scripts/build-word-examples.py"),
                    "--site", str(work / "out"), "--output", str(catalog)],
                   cwd=ROOT, check=True, capture_output=True, timeout=30)
    return catalog


class DutchAudio(unittest.TestCase):
    def test_collection_drives_exact_coverage_and_pack_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            stage(work, "config", "fixtures")
            for tree in ("content", "content-pt-br"):
                lesson = work / "fixtures/fd-03" / tree / LESSON.with_suffix(".md")
                with lesson.open("a", encoding="utf-8") as file:
                    file.write('\n{{< sound " e\u0301e\u0301n " >}}\n')
            result = build(work, "collection")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            authored = work / "readings.json"
            rows = audio["load"](ROOT / "data/pronunciations.json")
            next(row for row in rows if row["written"] == "d.w.z.")["synthesis"] = {
                "text": "dat wil zeggen", "reason": "Test an explicit editorial exception",
            }
            authored.write_text(audio["dump"](rows), encoding="utf-8")
            # Verify the historical bundle against the original (non-draft) collection.
            catalog = collection_catalog(work)
            plan = audio["clip_plan"](work / "out", catalog, authored)
            self.assertEqual(plan["words"]["d.w.z."], "dat wil zeggen")
            self.assertEqual(plan["words"]["één"], "1.")
            self.assertNotIn("e\u0301e\u0301n", plan["words"])
            for key in ("huis", "huizen", "man", "maan", "omblazen"):
                self.assertEqual(plan["words"][key], key)
            for key in ("Ik werk bij een bank.", "Er staat een bank bij de bushalte.", "Dit is een huis.", "Drie huizen."):
                self.assertEqual(plan["examples"][key], key)
            self.assertNotIn("“Ik zie een huis,” zegt het biggetje.", plan["examples"])

            ffmpeg = ffmpeg_path()
            if not ffmpeg:
                self.skipTest("Install the FD-02 dependencies or FFmpeg for clip validation")
            original_plan = audio["clip_plan"](work / "out", catalog, ROOT / "data/pronunciations.json")
            self.assertEqual(audio["verify_bundle"](BUNDLE, original_plan, ffmpeg), sum(map(len, original_plan.values())))
            recordings = audio["approved_clips"]()
            manifest = audio["load"](BUNDLE / "manifest.json")
            for key in ("huizen", "man", "Dit is een huis.", "Eén huis blijft staan."):
                self.assertEqual(manifest["clips"][key]["sha256"], audio["digest"](recordings[key]))
            output = work / "audio"
            texts = {text for clips in plan.values() for text in clips.values()}
            # Fill gaps with decodable bytes solely to exercise full coverage and corruption checks.
            offline = {text: recordings.get(text, recordings["man"]) for text in texts}
            audio["write_bundle"](output, plan, offline)
            count = audio["verify_bundle"](output, plan, ffmpeg)
            self.assertEqual(count, sum(map(len, plan.values())))

            index_file = output / "index.json"
            index = audio["load"](index_file)
            original = index_file.read_bytes()
            index_file.write_text('{"clips":', encoding="utf-8")
            with self.assertRaises(ValueError):
                audio["verify_bundle"](output, plan, ffmpeg)
            del index["clips"]["huizen"]
            index_file.write_text(audio["dump"](index), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "missing.*huizen"):
                audio["verify_bundle"](output, plan, ffmpeg)
            index_file.write_bytes(original)

            index = audio["load"](index_file)
            bucket, start, size = index["clips"]["huizen"]
            index["clips"]["huizen"] = [bucket, start, size + 1]
            index_file.write_text(audio["dump"](index), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "bounds|manifest"):
                audio["verify_bundle"](output, plan, ffmpeg)
            index_file.write_bytes(original)
            pack = output / index["packs"][bucket]
            pack.write_bytes(pack.read_bytes() + recordings["maan"])
            with self.assertRaisesRegex(ValueError, "fingerprint"):
                audio["verify_bundle"](output, plan, ffmpeg)
            pack.unlink()
            with self.assertRaisesRegex(ValueError, "Missing.*pack"):
                audio["verify_bundle"](output, plan, ffmpeg)

            audio["write_bundle"](work / "junk", plan, {**offline, "huizen": b"not an mp3"})
            with self.assertRaisesRegex(ValueError, "Undecodable MP3 for 'huizen'"):
                audio["verify_bundle"](work / "junk", plan, ffmpeg)
            with self.assertRaisesRegex(ValueError, "not available offline.*Drie huizen"):
                audio["get_recordings"]({"huizen", "Drie huizen."}, ffmpeg)

    def test_paid_path_sends_a_whole_phrase_and_can_repack_it_offline(self):
        ffmpeg = ffmpeg_path()
        if not ffmpeg:
            self.skipTest("Install the FD-02 dependencies for PCM encoding")
        try:
            import numpy as np
        except ImportError:
            self.skipTest("Install the FD-02 dependencies for PCM encoding")
        sentence = "Ik zie drie huizen."
        signal = (np.sin(np.arange(12000) * 0.1) * 8000).astype("<i2").tobytes()
        globals_ = audio["get_recordings"].__globals__
        with tempfile.TemporaryDirectory() as tmp, patch.object(sys, "path", [str(ROOT / "scripts"), *sys.path]):
            cache = Path(tmp)
            service = Mock(return_value=signal)
            with patch.dict(globals_, {"synthesize": service}):
                online = audio["get_recordings"]({sentence, "huizen"}, ffmpeg, cache=cache, api_key="test-key")
                service.assert_called_once_with(sentence, 0.95, "test-key")
                service.reset_mock()
                offline = audio["get_recordings"]({sentence, "huizen"}, ffmpeg, cache=cache)
                service.assert_not_called()
            self.assertEqual(online, offline)
            self.assertEqual(offline["huizen"], audio["approved_clips"]()["huizen"])

    @unittest.skipUnless(os.environ.get("PLAYWRIGHT"), "Set PLAYWRIGHT to run the mobile Chromium preview")
    def test_prefixed_preview_plays_full_dutch_bundle(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            result = stage_preview(work)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            result = subprocess.run(["node", str(ROOT / "tests/fd-07-preview.cjs"), str(work / "preview")],
                                    capture_output=True, text=True, timeout=60)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            print(result.stdout.strip())


def stage_preview(work):
    stage(work, "config", "fixtures", "data")
    (work / "static").mkdir()
    for pattern in ("*.mjs", "site.css", "word-examples.json", "pt-br-glosses.json"):
        for path in (ROOT / "static").glob(pattern):
            shutil.copyfile(path, work / "static" / path.name)
    mounted = work / "fixtures/fd-03/static"
    shutil.copyfile(ROOT / "static/mark.svg", mounted / "mark.svg")
    (mounted / "fonts").mkdir()
    for name in ("figtree.woff2", "instrument.woff2", "instrument-italic.woff2", "OFL-figtree.txt", "OFL-instrumentserif.txt"):
        shutil.copyfile(ROOT / "static/fonts" / name, mounted / "fonts" / name)
    shutil.copytree(BUNDLE, work / "static/audio")
    shutil.copytree(BUNDLE, mounted / "audio")
    # Collection replaces the base mounts; opt into reader assets only in this staging tree.
    with (work / "config/collection/hugo.toml").open("a", encoding="utf-8") as file:
        file.write('\n[[module.mounts]]\nsource = "static"\ntarget = "assets/frank-dutch"\n')
    return subprocess.run(
        ["hugo", "--environment", "collection", "--baseURL", "https://example.invalid/frank-dutch/",
         "--minify", "--panicOnWarning", "--destination", "preview"],
        cwd=work, env={**os.environ, "HUGO_PARAMS_AUDIOPREVIEW": "true"}, capture_output=True, text=True, timeout=120,
    )
