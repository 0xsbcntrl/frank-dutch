import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from test_fd_03_collection import ROOT, build, normalize, stage
from test_site import Page


SCRIPT = ROOT / "scripts/build-word-examples.py"
AUTHORED = ROOT / "data/word-examples.json"
CATALOG = ROOT / "static/word-examples.json"


def generate(site, output, authored=AUTHORED):
    return subprocess.run(
        ["python3", str(SCRIPT), "--site", str(site), "--authored", str(authored), "--output", str(output)],
        capture_output=True, text=True, timeout=30,
    )


class DutchWordExamples(unittest.TestCase):
    def test_collection_contract_and_checked_in_catalog(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp)
            stage(source, "config", "fixtures")
            result = build(source, "collection", "--buildDrafts")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            out = source / "out"
            file = source / "word-examples.json"
            result = generate(out, file)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(file.read_bytes(), CATALOG.read_bytes())

            catalog = json.loads(file.read_text(encoding="utf-8"))
            keys = {(lemma, key) for lemma, rules in catalog["senses"].items()
                    for rule in rules for key in rule["match"]}
            for locale in ("", "pt-br"):
                pages = (path for section in ("lessons", "stories")
                         for path in (out / locale / section).rglob("index.html"))
                rendered = {(normalize(word["data-word"]), normalize(word["data-gloss-key"]))
                            for path in pages for word in Page(path).words}
                self.assertEqual(keys, rendered)
            self.assertEqual(set(catalog["words"]), {lemma for lemma, _ in keys})

            again = source / "again.json"
            result = generate(out, again)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(file.read_bytes(), again.read_bytes())

    def test_invalid_default_and_second_sense_fail_with_their_exact_keys(self):
        cases = (
            ("bank", None, "no examples"),
            ("bench", None, "no examples"),
            ("bench", [["Er staat een bank.", "There's a bench.", "bank", ""]] * 2, "Brazilian Portuguese meaning"),
            ("bench", [["De bankjes staan hier.", "The benches are here.", "bank", "Os bancos ficam aqui."]] * 2, "not a whole form"),
            ("bench", [["Er staat een bank.", "There's a bench.", "bank", "Tem um banco."]] * 2, "duplicate phrase"),
            ("bench", [["Er staat een bank.", "There's a bench.", "bank", "Tem um banco."]], "two or three"),
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            index = root / "index.html"
            index.write_text(
                '<button data-word="bank" data-gloss="banco" data-gloss-key="bank">bank</button>'
                '<button data-word="bank" data-gloss="banco" data-gloss-key="bench">bank</button>', encoding="utf-8",
            )
            source = root / "authored.json"
            output = root / "word-examples.json"
            output.write_text("unchanged", encoding="utf-8")
            for gloss, rows, error in cases:
                with self.subTest(gloss=gloss, error=error):
                    authored = json.loads(AUTHORED.read_text(encoding="utf-8"))
                    authored["bank"][gloss] = rows
                    source.write_text(json.dumps(authored), encoding="utf-8")
                    result = generate(root, output, source)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(f"'bank' / '{gloss}'", result.stderr)
                    self.assertIn(error, result.stderr)
                    self.assertEqual(output.read_text(encoding="utf-8"), "unchanged")

    def test_collects_canonical_keys_and_requires_the_english_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            page = root / "index.html"
            output = root / "word-examples.json"
            page.write_text(
                '<button data-word="e&#769;e&#769;n" data-gloss="um" data-gloss-key=" one ">één</button>',
                encoding="utf-8",
            )
            result = generate(root, output)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(list(json.loads(output.read_text(encoding="utf-8"))["words"]), ["één"])
            page.write_text('<button data-word="één" data-gloss="um">één</button>', encoding="utf-8")
            result = generate(root, output)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("requires data-word and data-gloss-key", result.stderr)
