import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_fd_03_collection import ROOT, LESSON, build, stage


class DutchReadings(unittest.TestCase):
    def test_collection_drives_release_coverage_in_both_languages(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            stage(work, "config", "fixtures")
            for tree in ("content", "content-pt-br"):
                lesson = work / "fixtures/fd-03" / tree / LESSON.with_suffix(".md")
                with lesson.open("a", encoding="utf-8") as file:
                    file.write('\n{{< sound " e\u0301e\u0301n " >}}\n')
            result = build(work, "collection")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

            def run(*options):
                return subprocess.run(
                    [sys.executable, "scripts/build-pronunciations.py", "--site", str(work / "out"), *options],
                    cwd=ROOT, capture_output=True, text=True, timeout=30,
                )

            report = work / "report.json"
            result = run("--collect", str(report))
            self.assertEqual(result.returncode, 0, result.stderr)
            keys = json.loads(report.read_text(encoding="utf-8"))
            lesson_path = "lessons/everyday/first-words/index.html"
            scene_path = "stories/scene-fixture/index.html"
            for text, kind, path in (
                ("huis", "lemma", lesson_path), ("huizen", "surface", lesson_path),
                ("één", "sound", lesson_path), ("maan", "sound", lesson_path),
                ("Ik zie drie huizen.", "lesson phrase or answer", lesson_path),
                ("Drie huizen.", "recall answer", lesson_path),
                ("“Ik zie een huis,” zegt het biggetje.", "story line", scene_path),
            ):
                for prefix in ("", "pt-br/"):
                    self.assertIn(f"{kind} · {prefix}{path}", keys[text])
            self.assertNotIn("e\u0301e\u0301n", keys)
            self.assertEqual(keys["De bank is dicht."], [
                "popup default · bank · EN and pt-BR", "popup example · bank / bank · EN and pt-BR",
            ])
            self.assertEqual(keys["Er staat een bank bij de bushalte."], ["popup example · bank / bench · EN and pt-BR"])
            result = run("--check")
            self.assertEqual(result.returncode, 0, result.stderr)

            authored = work / "readings.json"
            rows = json.loads((ROOT / "data/pronunciations.json").read_text(encoding="utf-8"))
            authored.write_text(json.dumps([row for row in rows if row["written"] != "huizen"]), encoding="utf-8")
            result = run("--check", "--authored", str(authored))
            self.assertNotEqual(result.returncode, 0)
            missing_huizen = next(line for line in result.stderr.splitlines() if line.startswith("'huizen':"))
            sounds = "lessons/pronunciation/sounds/index.html"
            for prefix in ("", "pt-br/"):
                self.assertIn(f"surface · {prefix}{lesson_path}", missing_huizen)
                self.assertIn(f"sound · {prefix}{sounds}", missing_huizen)

            catalog_file = work / "catalog.json"
            catalog = json.loads((ROOT / "static/word-examples.json").read_text(encoding="utf-8"))
            bench = next(rule for rule in catalog["senses"]["bank"] if rule["match"] == ["bench"])
            bench["examples"][0] = ["De bank staat buiten.", "The bench is outside.", "bank", "site", "O banco fica do lado de fora."]
            catalog_file.write_text(json.dumps(catalog), encoding="utf-8")
            result = run("--check", "--catalog", str(catalog_file))
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("'De bank staat buiten.': popup example · bank / bench · EN and pt-BR", result.stderr)

            localized = work / "out/pt-br" / lesson_path
            localized.write_text(localized.read_text(encoding="utf-8").replace("huizen", "huisjes"), encoding="utf-8")
            result = run("--check")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(f"Dutch reading keys or popup senses differ between EN and pt-BR: {lesson_path}", result.stderr)
