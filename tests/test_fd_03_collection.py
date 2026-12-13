import json
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import unittest

from test_site import Page


ROOT = Path(__file__).resolve().parents[1]
normalize = runpy.run_path(str(ROOT / "scripts/study_key.py"))["normalize_study_text"]
LESSON = Path("lessons/everyday/first-words")
SCENE = Path("stories/scene-fixture")
SCRIPT = (
    "Ik lees ’s avonds.\n"
    "Ik zie ’t huis.\n"
    "“Ik zie een huis,” zegt het biggetje.\n"
    "Hij staat vroeg op.\n"
    "De tv-gids ligt op tafel.\n"
    "Ik kom om 8 uur, d.w.z. over één uur.\n"
    "Ik zit op de bank.\n"
    "Ik werk bij een bank."
)


def stage(target, *directories):
    for name in ("hugo.toml", "go.mod", "go.sum"):
        shutil.copyfile(ROOT / name, target / name)
    for name in ("layouts", "i18n", *directories):
        shutil.copytree(ROOT / name, target / name)
    if "data" not in directories:
        (target / "data").mkdir()
        shutil.copyfile(ROOT / "data/passage_audio.json", target / "data/passage_audio.json")


def build(source, environment, *options):
    return subprocess.run(
        ["hugo", "--environment", environment, "--panicOnWarning", "--destination", "out", *options],
        cwd=source, capture_output=True, text=True, timeout=120,
    )


def word_keys(page):
    return [(word["surface"], word["data-word"], word["data-gloss-key"]) for word in page.words]


class CollectionBuild(unittest.TestCase):
    def test_shared_normalization_vectors(self):
        vectors = json.loads((ROOT / "tests/fixtures/study-keys.json").read_text(encoding="utf-8"))
        for source, expected in vectors:
            with self.subTest(source=source):
                self.assertEqual(normalize(source), expected)

    def test_render_without_production_content_or_derivatives(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp)
            stage(source, "config", "fixtures")
            # Probe canonical equivalence without changing the displayed spelling.
            for tree in ("content", "content-pt-br"):
                lesson = source / "fixtures/fd-03" / tree / LESSON.with_suffix(".md")
                with lesson.open("a", encoding="utf-8") as file:
                    file.write('\n{{< sound "één" >}}\n\n{{< sound "e\u0301e\u0301n" >}}\n')
                    file.write('\n{{< w "e\u0301e\u0301n" "one" >}}\n')
            result = build(source, "collection")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            out = source / "out"
            for absent in ("audio", "word-examples.json", "pt-br-glosses.json", "lessons/hangul"):
                self.assertFalse((out / absent).exists(), absent)
            self.assertTrue((out / "art/scene-fixture.svg").is_file())

            for locale, html_lang, localized_house in (("", "en", "house"), ("pt-br", "pt-br", "casa")):
                path = out / locale
                lesson = Page(path / LESSON / "index.html")
                scene = Page(path / SCENE / "index.html")
                library = Page(path / "stories/index.html")
                for page in (lesson, scene, library):
                    self.assertEqual(page.select("html")[0]["lang"].lower(), html_lang)
                    self.assertFalse(page.select("script", attr="id", value="frank-vocabulary"))
                    self.assertEqual(page.select("meta", attr="name", value="robots")[0]["content"], "noindex, nofollow")
                    self.assertTrue(page.select("p", attr="lang", value="nl"))
                self.assertIn('<p class="study-title" lang="nl">Een huis</p>',
                              (path / SCENE / "index.html").read_text(encoding="utf-8"))
                self.assertIn('<p lang="nl">De drie biggetjes</p>',
                              (path / "stories/index.html").read_text(encoding="utf-8"))
                self.assertFalse(library.select("a", attr="href", value=f"/{locale + '/' if locale else ''}stories/scene-fixture/"))

                self.assertIn(("huizen", "huis", "house"), word_keys(lesson))
                self.assertEqual(next(w for w in lesson.words if w["surface"] == "huizen")["data-gloss"], localized_house)
                self.assertTrue(all(w["lang"] == "nl" for w in lesson.words + scene.words))
                self.assertEqual(lesson.answers, ["Drie huizen.", "Eén huis blijft staan.", "De wolf blaast twee huizen om."])
                self.assertEqual(lesson.full_lines, ["Dit is een huis.", "Ik zie drie huizen.", "Eén huis blijft staan.",
                                                    "Drie biggetjes bouwen drie huizen.", "De wolf blaast twee huizen om."])
                self.assertEqual([p["lang"] for p in lesson.select("p", attr="class", value="recall-answer")], ["nl"] * 3)
                phrase_hints = [p["data-phrase-pronunciation"] for p in lesson.select("p") if "data-phrase-pronunciation" in p]
                self.assertEqual(phrase_hints, lesson.full_lines + lesson.answers)
                self.assertEqual([b["data-say"] for b in lesson.select("button", attr="data-audio-library", value="examples")], phrase_hints)
                sounds = [b["data-say"] for b in lesson.select("button") if "data-say" in b and "data-audio-library" not in b]
                self.assertEqual(sounds, ["man", "maan", "één", "e\u0301e\u0301n"])
                self.assertEqual(list(map(normalize, sounds[-2:])), ["één", "één"])
                surface, lemma, gloss_key = word_keys(lesson)[-1]
                self.assertEqual(surface, "e\u0301e\u0301n")
                self.assertEqual((normalize(lemma), gloss_key), ("één", "one"))

                [passage] = scene.select("audio")
                self.assertEqual(passage["data-passage"], SCRIPT)
                self.assertNotIn("src", passage)
                self.assertEqual(scene.full_lines, SCRIPT.splitlines())
                self.assertEqual([p["data-story-pronunciation"] for p in scene.select("p") if "data-story-pronunciation" in p], scene.full_lines)
                for item in (("’s avonds", "’s avonds", "in the evening"), ("’t", "het", "the, informal"),
                             ("staat", "opstaan", "get up"), ("tv-gids", "tv-gids", "TV guide"),
                             ("d.w.z.", "d.w.z.", "that is"), ("één", "één", "one"),
                             ("bank", "bank", "bench"), ("bank", "bank", "bank")):
                    self.assertIn(item, word_keys(scene))
                if locale:
                    self.assertEqual([w["data-gloss"] for w in scene.words if w["data-word"] == "bank"], ["banco", "banco"])
                else:
                    english_keys = word_keys(lesson), word_keys(scene)
                self.assertEqual((word_keys(lesson), word_keys(scene)), english_keys)

    def test_blank_recall_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp)
            stage(source, "config", "fixtures")
            lesson = source / "fixtures/fd-03/content" / LESSON.with_suffix(".md")
            with lesson.open("a", encoding="utf-8") as file:
                file.write('\n{{< recall "Say a word." "  " >}}\n')
            result = build(source, "collection")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("non-empty study answer", result.stderr)

    def test_publication_rejects_fixture_and_incomplete_reader_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp)
            stage(source, "content", "content-pt-br", "data")
            assets = list((ROOT / "static").glob("*.mjs")) + [ROOT / "static" / path for path in (
                "site.css", "audio/index.json", "audio/examples/index.json", "word-examples.json", "pt-br-glosses.json",
            )]
            for asset in assets:
                target = source / asset.relative_to(ROOT)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(asset, target)
            fixture = source / "content/stories/scene-fixture.md"
            shutil.copyfile(ROOT / "fixtures/fd-03/content" / SCENE.with_suffix(".md"), fixture)
            result = build(source, "production")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Collection-only page cannot be published", result.stderr)

            fixture.unlink()
            (source / "static/audio/index.json").write_text('{"packs": ["test.bin"]}', encoding="utf-8")
            (source / "static/word-examples.json").write_text('{"words": {}}', encoding="utf-8")
            result = build(source, "production")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Empty or incomplete reader data: audio/index.json", result.stderr)
            self.assertIn("Empty or incomplete reader data: word-examples.json", result.stderr)
