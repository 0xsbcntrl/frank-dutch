import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_fd_03_collection import ROOT, LESSON, SCENE, build, stage, word_keys
from test_site import Page

PILOT = Path("fixtures/fd-03")
LESSON_MD = LESSON.with_suffix(".md")
SCRIPT = ROOT / "scripts/build-pt-br.py"
TRANSLATIONS = Path("data/pt-br-translations.json")
CATALOG = Path("static/word-examples.json")
GLOSSES = Path("static/pt-br-glosses.json")
COPY = Path("data/pt-br-copy.json")
REFERENCE = "https://en.wikisource.org/wiki/English_Fairy_Tales/The_Story_of_the_Three_Little_Pigs"
EMBED = "https://archive.org/embed/englishfairytal00jacogoog"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def run(root, *args):
    return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=root, capture_output=True, text=True, timeout=30)


def stage_inputs(root):
    stage(root, "config", "fixtures")
    shutil.rmtree(root / PILOT / "content-pt-br")
    for path in (TRANSLATIONS, CATALOG, Path("data/references.yaml")):
        (root / path.parent).mkdir(exist_ok=True)
        shutil.copyfile(ROOT / path, root / path)


class PortugueseStudyBuild(unittest.TestCase):
    def test_collection_generates_artifacts_and_preserves_study_contract_in_html(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            stage_inputs(root)
            result = run(root, "--collect", "strings.json")
            self.assertEqual(result.returncode, 0, result.stderr)
            keys = load(root / "strings.json")
            for key in (
                "Compare ⟦0⟧ with ⟦1⟧.", "When to use it", "More than one house",
                "Listen to the short vowel", "This is a house.", "Outline of a house",
                "Use the plural after three.", "I read in the evening.", "bench", "bank",
                "The Story of the Three Little Pigs", "Internet Archive",
                "Read the transcribed chapter or browse the 1890 edition in the Internet Archive scan.",
                "These lines are practice for the pilot, not a retelling. In the 1890 tale, the third house is made of bricks. The pilot uses ⟦0⟧ (stone) instead. [Read the 1890 version]⟦1⟧.",
            ):
                self.assertIn(key, keys)
            self.assertTrue(set(keys).isdisjoint({"huis", "huizen", "steen", "art/scene-fixture.svg", "Een huis", "Drie huizen.", "maan", REFERENCE, EMBED}))
            self.assertNotIn("Ik werk bij een bank.", keys)
            self.assertFalse((root / GLOSSES).exists())

            result = run(root)
            self.assertEqual(result.returncode, 0, result.stderr)
            for path in (PILOT / "content-pt-br" / LESSON_MD, PILOT / "content-pt-br" / SCENE.with_suffix(".md"), GLOSSES, COPY):
                self.assertEqual((root / path).read_bytes(), (ROOT / path).read_bytes(), path)
            glosses = load(root / GLOSSES)
            self.assertEqual((glosses["bank"], glosses["bench"], glosses["house"]), ("banco", "banco", "casa"))

            result = build(root, "collection")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            en_lesson, br_lesson = (Page(root / "out" / prefix / LESSON / "index.html") for prefix in ("", "pt-br"))
            en_scene, br_scene = (Page(root / "out" / prefix / SCENE / "index.html") for prefix in ("", "pt-br"))
            for en, br in ((en_lesson, br_lesson), (en_scene, br_scene)):
                self.assertEqual(word_keys(en), word_keys(br))
                self.assertEqual(en.full_lines, br.full_lines)
                self.assertEqual(en.answers, br.answers)
                attrs = {"data-say", "data-audio-library", "data-passage", "data-phrase-pronunciation", "data-story-pronunciation"}
                study_data = lambda page: [(tag, {k: v for k, v in data.items() if k in attrs}) for tag, data in page.tags if attrs & data.keys()]
                self.assertEqual(study_data(en), study_data(br))
            for prefix, lesson, scene, expected in (
                ("", en_lesson, en_scene, ("Listen to the short vowel", "One house", "Outline of a house", "The Story of the Three Little Pigs")),
                ("pt-br/", br_lesson, br_scene, ("Ouvir a vogal curta", "Uma casa", "Contorno de uma casa", "A história dos três porquinhos")),
            ):
                sound, cell, alt, reference = expected
                html = (root / "out" / prefix / LESSON / "index.html").read_text(encoding="utf-8")
                self.assertIn(f'data-say="man">{sound}</button>', html)
                self.assertIn(f"{cell}</td>", " ".join(html.split()).replace(" </td>", "</td>"))
                self.assertIn(
                    '<span lang="nl">huis</span> com <span lang="nl">huizen</span>' if prefix
                    else '<span lang="nl">huis</span> with <span lang="nl">huizen</span>', html,
                )
                self.assertTrue(lesson.select("a", attr="href", value=f"/{prefix}stories/drie-biggetjes/"))
                [image] = scene.select("img", attr="alt", value=alt)
                self.assertEqual(image["src"], "/art/scene-fixture.svg")
                [link] = scene.select("a", attr="href", value=REFERENCE)
                self.assertEqual((link["data-reference"], link["data-reference-embed"]), (reference, EMBED))
                scene_html = (root / "out" / prefix / SCENE / "index.html").read_text(encoding="utf-8")
                self.assertIn('<span lang="nl">steen</span>', scene_html)
                self.assertIn("Leia a versão de 1890" if prefix else "Read the 1890 version", scene_html)
                self.assertIn("Leia a transcrição" if prefix else "Read the transcribed chapter", link["data-reference-note"])

    def test_caption_translates_without_touching_media_and_inline_urls(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            stage_inputs(root)
            source = root / PILOT / "content" / SCENE.with_suffix(".md")
            value = source.read_text(encoding="utf-8")
            source.write_text(value.replace("image_alt:", "caption: A house of stone\nimage_alt:")
                              + "\nGo to https://example.invalid/a?voice=nl-NL for the map.\n", encoding="utf-8")
            result = run(root, "--collect", "strings.json")
            self.assertEqual(result.returncode, 0, result.stderr)
            keys = load(root / "strings.json")
            self.assertIn("A house of stone", keys)
            self.assertIn("Go to ⟦0⟧ for the map.", keys)
            translations = load(root / TRANSLATIONS)
            translations.update({"A house of stone": "Uma casa de pedra", "Go to ⟦0⟧ for the map.": "Veja o mapa em ⟦0⟧."})
            write(root / TRANSLATIONS, translations)
            result = run(root)
            self.assertEqual(result.returncode, 0, result.stderr)
            rendered = (root / PILOT / "content-pt-br" / SCENE.with_suffix(".md")).read_text(encoding="utf-8")
            self.assertIn("caption: Uma casa de pedra\n", rendered)
            self.assertIn("study_title: Een huis\n", rendered)
            self.assertIn("image: art/scene-fixture.svg\n", rendered)
            self.assertIn("Veja o mapa em https://example.invalid/a?voice=nl-NL.", rendered)

    def test_missing_and_damaged_placeholders_do_not_publish_any_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            stage_inputs(root)
            original = load(root / TRANSLATIONS)
            key = "Compare ⟦0⟧ with ⟦1⟧."
            for replacement in (None, "Compare ⟦0⟧.", "Compare ⟦0⟧ e ⟦0⟧ e ⟦1⟧.", "Compare ⟦0⟧ e ⟦01⟧.", "Compare ⟦0⟧ e ⟦1⟧ ⟦x⟧."):
                with self.subTest(replacement=replacement):
                    translations = dict(original)
                    if replacement is None:
                        del translations[key]
                    else:
                        translations[key] = replacement
                    write(root / TRANSLATIONS, translations)
                    result = run(root)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(key, result.stderr)
                    self.assertIn("Missing" if replacement is None else "Placeholders changed", result.stderr)
                    self.assertFalse((root / PILOT / "content-pt-br").exists())
                    self.assertFalse((root / GLOSSES).exists())

    def test_renaming_a_slug_only_removes_owned_generated_pages(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            stage_inputs(root)
            result = run(root)
            self.assertEqual(result.returncode, 0, result.stderr)
            source = root / PILOT / "content" / LESSON_MD
            output = root / PILOT / "content-pt-br" / LESSON_MD
            outside = root / "elsewhere.md"
            outside.write_bytes(output.read_bytes())
            unrelated = output.parent / "unrelated.md"
            unrelated.write_text("Keep me.", encoding="utf-8")
            symlink = output.parent / "linked.md"
            symlink.symlink_to(outside)
            original = source.read_bytes()
            renamed = source.with_name("new-words.md")
            source.rename(renamed)
            result = run(root)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Removed orphan localized page: lessons/everyday/first-words.md", result.stdout)
            self.assertEqual(output.with_name("new-words.md").read_bytes(), outside.read_bytes())
            self.assertEqual(renamed.read_bytes(), original)
            self.assertEqual(unrelated.read_text(encoding="utf-8"), "Keep me.")
            self.assertTrue(symlink.is_symlink())
            self.assertFalse(output.exists())

    def test_every_catalog_phrase_has_localized_copy_and_a_broken_sense_blocks_release(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            stage_inputs(root)
            result = run(root, "--collect", "strings.json")
            self.assertEqual(result.returncode, 0, result.stderr)
            keys = set(load(root / "strings.json"))
            authored = load(ROOT / "data/word-examples.json")
            catalog = load(root / CATALOG)
            for lemma, rules in catalog["senses"].items():
                self.assertIn(catalog["words"][lemma], [rule["examples"] for rule in rules])
                for rule in rules:
                    [gloss] = rule["match"]
                    self.assertEqual([(nl, en, target, pt) for nl, en, target, _, pt in rule["examples"]],
                                     [tuple(row) for row in authored[lemma][gloss]])
                    for _, english, _, _, brazilian in rule["examples"]:
                        self.assertIn(english, keys)
                        self.assertNotEqual(brazilian.strip(), "", english)

            catalog["senses"]["bank"][1]["examples"][0].pop()
            write(root / CATALOG, catalog)
            result = run(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("'bank' / 'bench'", result.stderr)
            self.assertIn("Ik zit op de bank in het park.", result.stderr)

            shutil.copytree(ROOT / "content", root / "content")
            shutil.copytree(ROOT / "content-pt-br", root / "content-pt-br")
            assets = [path.relative_to(ROOT) for path in (ROOT / "static").glob("*.mjs")]
            assets += [Path("static") / name for name in ("site.css", "audio/index.json", "audio/examples/index.json")]
            for path in [*assets, GLOSSES]:
                target = root / path
                target.parent.mkdir(exist_ok=True, parents=True)
                shutil.copyfile(ROOT / path, target)
            result = build(root, "production")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('Missing pt-BR catalog meaning for "bank" / "bench"', result.stderr)
