"""Verify what the production Hugo build actually ships, at root and at its project URL."""

from hashlib import sha256
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import posixpath
import re
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import unquote, urljoin, urlsplit
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
# Release policy from FD-16, independent of the Hugo config under test.
PROJECT = "https://0xsbcntrl.github.io/frank-dutch/"
ROOT_BASE = "https://example.invalid/"
START = "lessons/pronunciation/sounds/"
WORDS = "lessons/everyday/first-words/"
LOCALES = {"en": "", "pt-BR": "pt-br/"}
FINGERPRINT = re.compile(r"\.[0-9a-f]{64}(?=\.[^.]+$)")


def clean(text):
    return " ".join(text.split())


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.tags = []
        self.active = []
        self.text = {}
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append((tag, attrs))
        if tag in ("p", "button", "summary"):
            self.active.append((tag, id(attrs)))
            self.text[id(attrs)] = ""

    def handle_endtag(self, tag):
        if self.active and self.active[-1][0] == tag:
            self.active.pop()

    def handle_data(self, data):
        for _, key in self.active:
            self.text[key] += data

    def select(self, tag, *, attr=None, value=None, **attrs):
        # The content-slice tests also use this parser for their isolated builds.
        if attr is not None:
            attrs[attr] = value
        return [row for name, row in self.tags if name == tag and
                all(row.get(key) == value for key, value in attrs.items())]

    @property
    def words(self):
        return [dict(row, surface=self.content(row)) for row in self.select("button") if "data-word" in row]

    @property
    def full_lines(self):
        return [self.content(row) for row in self.classes("p", "study-line")]

    @property
    def answers(self):
        return [self.content(row) for row in self.classes("p", "recall-answer")]

    def classes(self, tag, name):
        return [row for row in self.select(tag) if name in row.get("class", "").split()]

    def attr(self, tag, attr):
        return [row[attr] for row in self.select(tag) if attr in row]

    def content(self, attrs):
        return clean(self.text[id(attrs)])


def route(path):
    return path.removesuffix("index.html")


def locations(path):
    return [node.text for node in ET.parse(path).findall(".//{*}loc")]


class PublishedSite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        work = Path(cls.enterClassContext(tempfile.TemporaryDirectory(prefix="frank-dutch-site-")))
        cls.sites = {}
        for base, name in ((ROOT_BASE, "root"), (PROJECT, "project")):
            supplied = os.environ.get("FD18_CANDIDATE") if base == PROJECT else None
            output = Path(supplied).resolve() if supplied else work / name
            if not supplied:
                command = ["hugo", "--environment", "production", "--minify", "--panicOnWarning",
                           "--destination", str(output)]
                if base == ROOT_BASE:
                    command.extend(["--baseURL", base])
                subprocess.run(command, cwd=ROOT, check=True, timeout=120)
            cls.sites[base] = (output, {
                route(path.relative_to(output).as_posix()): Page(path) for path in output.rglob("*.html")
            })

    def local_file(self, url, base, output, page=""):
        resolved = urlsplit(urljoin(base + page, url))
        site = urlsplit(base)
        self.assertEqual((resolved.scheme, resolved.netloc), (site.scheme, site.netloc), url)
        path = unquote(resolved.path)
        self.assertEqual(posixpath.normpath(path) + ("/" if path.endswith("/") and path != "/" else ""), path, url)
        self.assertTrue(path.startswith(site.path), (page, url))
        target = output / path.removeprefix(site.path)
        if path.endswith("/"):
            target /= "index.html"
        self.assertTrue(target.is_file(), (page, url))
        return target

    def test_inventory_and_all_linked_assets(self):
        for base, (output, pages) in self.sites.items():
            subprocess.run([sys.executable, str(ROOT / "scripts/check-release.py"), str(output)], check=True)
            references = set()
            for path, page in pages.items():
                for tag, row in page.tags:
                    for attr in ("href", "src", "data-audio-index", "data-phrase-audio-index", "data-examples", "data-glosses"):
                        if not (url := row.get(attr)):
                            continue
                        address = urlsplit(urljoin(base + path, url))
                        if address.netloc == urlsplit(base).netloc:
                            self.local_file(url, base, output, path)
                        else:
                            self.assertEqual((tag, attr, address.scheme), ("a", "href", "https"), (path, url))
                            self.assertEqual(row.get("aria-haspopup"), "dialog", (path, url))
                            self.assertNotEqual(row.get("target"), "_blank", (path, url))
                            self.assertTrue(all(row.get(field) for field in ("data-reference", "data-publisher", "data-reference-note")))
                            [frame] = page.select("iframe", id="reference-frame")
                            self.assertIn("sandbox", frame)
                            self.assertNotIn("src", frame)
                            references.add(url)
            self.assertTrue(references)

    def test_routes_alternates_and_indexing(self):
        for base, (output, pages) in self.sites.items():
            self.assertCountEqual(locations(output / "sitemap.xml"),
                                  [base + part for part in ("en/sitemap.xml", "pt-br/sitemap.xml")])
            en = {path for path in pages if not path.startswith(("pt-br/", "en/"))}
            br = {path.removeprefix("pt-br/") for path in pages if path.startswith("pt-br/")}
            self.assertEqual(en, br)
            alias = pages["en/"]
            self.assertEqual(alias.select("link", rel="canonical")[0]["href"], base)
            self.assertEqual(alias.select("meta", **{"http-equiv": "refresh"})[0]["content"], "0; url=" + base)
            for locale, mount in LOCALES.items():
                sitemap = output / locale.lower() / "sitemap.xml"
                self.assertCountEqual(locations(sitemap), [base + mount + path for path in en - {"404.html"}])
                for path in en:
                    with self.subTest(base=base, path=mount + path):
                        page = pages[mount + path]
                        [html] = page.select("html")
                        self.assertEqual(html["lang"].lower(), locale.lower())
                        self.assertEqual([link["href"] for link in page.select("link", rel="canonical")], [base + mount + path])
                        self.assertCountEqual([(link["hreflang"], link["href"]) for link in page.select("link", rel="alternate")],
                                              [(lang, base + part + path) for lang, part in LOCALES.items()])
                        other, directory = next((lang, part) for lang, part in LOCALES.items() if lang != locale)
                        [switch] = page.classes("a", "language-switch")
                        self.assertEqual((switch["hreflang"], urljoin(base, switch["href"])), (other, base + directory + path))
                        self.assertNotRegex(" ".join(row["content"] for row in page.select("meta", name="robots")), r"\bnoindex\b")
            rules = [line.strip() for line in (output / "robots.txt").read_text().splitlines() if line.strip()]
            self.assertIn("User-agent: *", rules)
            self.assertFalse(any(re.match(r"(?i)disallow\s*:\s*\S", line) for line in rules), rules)

    def reader_assets(self, base, output, page):
        [entry] = page.select("script", id="frank-vocabulary")
        self.assertEqual(entry["data-study-language"], "nl")
        self.assertEqual(entry["type"], "module")
        urls = {"vocabulary.mjs": entry["src"]}
        for attr, name in (("audio-index", "audio/index.json"), ("phrase-audio-index", "audio/examples/index.json"),
                           ("examples", "word-examples.json"), ("glosses", "pt-br-glosses.json")):
            urls[name] = entry[f"data-{attr}"]
        for name in ("site.css", "browse.mjs", "references.mjs"):
            candidates = page.attr("link", "href") if name.endswith(".css") else page.attr("script", "src")
            [urls[name]] = [url for url in candidates if FINGERPRINT.sub("", urlsplit(url).path) == urlsplit(base).path + name]
        if page.classes("section", "home-story"):
            [urls["featured-story.mjs"]] = [url for url in page.attr("script", "src") if "/featured-story." in url]
        for name, url in urls.items():
            file = self.local_file(url, base, output)
            stem, ext = name.rsplit(".", 1)
            self.assertEqual(file.relative_to(output).as_posix(), f"{stem}.{sha256(file.read_bytes()).hexdigest()}.{ext}")
            if name == "site.css":
                for font in re.findall(r'url\(["\']?([^"\')]+)', file.read_text()):
                    self.local_file(font, base, output, file.name)
        return urls

    def test_reader_assets_are_fingerprinted_on_every_page(self):
        for base, (output, pages) in self.sites.items():
            for path, page in pages.items():
                if path == "en/":  # Hugo's language redirect has no reader UI.
                    continue
                with self.subTest(base=base, path=path):
                    self.reader_assets(base, output, page)

    def test_study_parity_and_complete_audio(self):
        manifest = json.loads((ROOT / "release-data/audio/manifest.json").read_text())["clips"]
        for base, (output, pages) in self.sites.items():
            assets = self.reader_assets(base, output, pages[""])
            def load(name):
                return json.loads(self.local_file(assets[name], base, output).read_text())

            glosses = load("pt-br-glosses.json")
            examples = load("word-examples.json")["senses"]
            words, phrases, senses, used_passages = set(), set(), set(), set()
            for path, en in pages.items():
                if path.startswith(("en/", "pt-br/")):
                    continue
                br = pages["pt-br/" + path]
                with self.subTest(base=base, path=path):
                    self.assertEqual(en.full_lines, br.full_lines)
                    self.assertEqual(en.answers, br.answers)
                    for tag, attr in (("button", "data-say"), ("span", "data-sound-pronunciation"),
                                      ("p", "data-phrase-pronunciation"), ("p", "data-story-pronunciation"),
                                      ("audio", "data-passage"), ("audio", "src")):
                        self.assertEqual(en.attr(tag, attr), br.attr(tag, attr))
                    en_words, br_words = ([row for row in page.select("button") if "data-word" in row] for page in (en, br))
                    self.assertEqual(len(en_words), len(br_words))
                    for a, b in zip(en_words, br_words):
                        self.assertEqual((en.content(a), a["data-word"], a["data-gloss-key"], a["class"]),
                                         (br.content(b), b["data-word"], b["data-gloss-key"], b["class"]))
                        self.assertEqual((a["lang"], b["lang"]), ("nl", "nl"))
                        self.assertEqual(a["data-gloss"], a["data-gloss-key"])
                        self.assertEqual(b["data-gloss"], glosses[a["data-gloss-key"]])
                        words.update([en.content(a), a["data-word"]])
                        senses.add((a["data-word"], a["data-gloss-key"]))
                    lines, answers = en.full_lines, en.answers
                    for page in (en, br):
                        cards = page.classes("details", "recall")
                        self.assertEqual(len(cards), len(answers))
                        self.assertTrue(all("open" not in card for card in cards))
                    lesson_clips = en.attr("button", "data-say")
                    example_clips = en.select("button", **{"data-audio-library": "examples"})
                    example_text = [row["data-say"] for row in example_clips]
                    self.assertEqual(example_text, en.attr("p", "data-phrase-pronunciation"))
                    if path.startswith("lessons/"):
                        self.assertEqual(example_text, lines + answers)
                    phrases.update(example_text)
                    words.update(set(lesson_clips) - set(example_text))
                    spreads = en.classes("section", "spread")
                    passages = en.select("audio")
                    self.assertEqual(len(passages), len(spreads))
                    if spreads:
                        self.assertEqual([line for row in passages for line in row["data-passage"].splitlines()], lines)
                        self.assertEqual(en.attr("p", "data-story-pronunciation"), lines)
                        for row in passages:
                            self.assertIn("controls", row)
                            self.assertEqual(row["preload"], "none")
                            digest = sha256(f'{row["data-passage-revision"]}\n{row["data-passage"]}'.encode()).hexdigest()[:20]
                            clip = self.local_file(row["src"], base, output)
                            self.assertEqual(clip.name, digest + ".mp3")
                            approved = ROOT / "fixtures/fd-08/audio/passages" / clip.name
                            self.assertEqual(sha256(clip.read_bytes()).digest(), sha256(approved.read_bytes()).digest())
                            used_passages.add(clip)

            self.assertEqual(used_passages, set((output / "audio/passages").glob("*.mp3")))
            self.assertTrue(senses)
            for lemma, gloss in senses:
                [sense] = [row for row in examples[lemma] if gloss in row["match"]]
                self.assertIn(len(sense["examples"]), (2, 3))
                self.assertEqual(len({row[0] for row in sense["examples"]}), len(sense["examples"]))
                for dutch, en, target, _source, br in sense["examples"]:
                    self.assertTrue(en.strip() and br.strip() and target)
                    self.assertRegex(dutch, rf"(?i)(?<!\w){re.escape(target)}(?!\w)")
                    phrases.add(dutch)
            self.assertEqual({(lemma, gloss) for lemma, rows in examples.items() for row in rows for gloss in row["match"]}, senses)
            for name, required in (("audio/index.json", words), ("audio/examples/index.json", phrases)):
                index = load(name)
                self.assertEqual(set(index["clips"]), required)
                packs = [self.local_file(pack, base, output, name).read_bytes() for pack in index["packs"]]
                for text, (pack, start, size) in index["clips"].items():
                    self.assertTrue(0 <= pack < len(packs) and start >= 0 and size > 100, text)
                    clip = packs[pack][start:start + size]
                    self.assertEqual(len(clip), size, text)
                    self.assertEqual(sha256(clip).hexdigest(), manifest[text]["sha256"], text)

    def test_curriculum_and_story_discovery(self):
        for base, (_, pages) in self.sites.items():
            for mount in LOCALES.values():
                def hrefs(page, cls):
                    return [urljoin(base, row["href"]) for row in pages[mount + page].classes("a", cls)]

                self.assertEqual(hrefs(START, "next-page"), [base + mount + WORDS])
                lesson = pages[mount + WORDS]
                [nav] = lesson.classes("nav", "series-nav")
                start = lesson.tags.index(("nav", nav))
                end = next(i for i, (tag, _) in enumerate(lesson.tags) if tag == "footer")
                self.assertEqual([urljoin(base, row["href"]) for tag, row in lesson.tags[start:end] if tag == "a"],
                                 [base + mount + START])
                taught = [lesson.content(row) for row in lesson.classes("p", "study-line")]
                cards = [lesson.content(row) for row in lesson.classes("p", "recall-answer")]
                self.assertIn("Eén huis blijft staan.", taught)
                self.assertIn("Eén huis blijft staan.", cards)
                for phrase in ("Drie huizen.", "De wolf blaast twee huizen om."):
                    self.assertIn(phrase, cards)
                    self.assertTrue(any(phrase.rstrip(".").casefold() in line.casefold() for line in taught))
                self.assertTrue(any(lesson.content(row) == "huizen" and row.get("data-word") == "huis"
                                    for row in lesson.classes("button", "is-focus")))
                catalog = hrefs("stories/", "story-card")
                featured = pages[mount].attr("template", "data-home-story-choice")
                self.assertTrue(catalog)
                self.assertCountEqual([base + mount + "stories/" + slug + "/" for slug in featured], catalog)
                [fallback] = pages[mount].classes("section", "home-story")
                self.assertIn(fallback["data-featured-slug"], featured)
                for url in catalog:
                    story = pages[url.removeprefix(base)]
                    self.assertTrue(story.classes("section", "spread"))
                    [note] = story.select("section", id="behind-the-story")
                    [heading] = story.select("h2", id=note["aria-labelledby"])
                    last_spread = max(story.tags.index(("section", row)) for row in story.classes("section", "spread"))
                    self.assertLess(last_spread, story.tags.index(("section", note)))
                    self.assertLess(story.tags.index(("section", note)), story.tags.index(("h2", heading)))
                    [reference] = [row for row in story.select("a") if row.get("data-reference")]
                    self.assertTrue(reference.get("data-embed-note"))
                    if embed := reference.get("data-reference-embed"):
                        self.assertEqual(urlsplit(embed).scheme, "https")
                        self.assertTrue(reference.get("data-embed-publisher"))
                    self.assertTrue(all(row.get("alt") for row in story.select("img") if "/art/" in row.get("src", "")))
