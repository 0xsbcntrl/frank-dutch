from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import json
import re
import unittest

PUBLIC = Path("public")
BASE = "/frank-korean/"
HANGUL = re.compile(r"[가-힣]")


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.tags = []
        self.words = []
        self.lines = []
        self.word = None
        self.line = None
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append((tag, attrs))
        if tag == "p" and "korean-line" in attrs.get("class", "").split():
            self.line = ""
        if tag == "button" and "data-word" in attrs:
            self.word = attrs
            self.words.append(attrs)
            attrs["surface"] = ""

    def handle_data(self, data):
        if self.word is not None:
            self.word["surface"] += data
        if self.line is not None and self.word is None:
            self.line += data

    def handle_endtag(self, tag):
        if tag == "p" and self.line is not None:
            self.lines.append(self.line)
            self.line = None
        if tag == "button":
            self.word = None

    def select(self, tag, *, attr=None, value=None):
        return [
            attrs for name, attrs in self.tags
            if tag == name and (attr is None or attrs.get(attr) == value)
        ]


class PublishedSite(unittest.TestCase):
    def test_internal_navigation_and_assets_use_the_project_prefix(self):
        for path in PUBLIC.rglob("index.html"):
            if "/page/" in str(path):
                continue
            for tag, attrs in Page(path).tags:
                if tag not in ("a", "img", "link", "script"):
                    continue
                url = attrs.get("href") or attrs.get("src") or ""
                link = urlsplit(url)
                if link.scheme or link.netloc or not link.path:
                    continue
                with self.subTest(page=path, link=url):
                    self.assertTrue(link.path.startswith(BASE))
                    target = PUBLIC / unquote(link.path[len(BASE):])
                    self.assertTrue(target.is_file() or (target / "index.html").is_file())

    def test_home_links_to_first_words_hangul_and_stories(self):
        home = Page(PUBLIC / "index.html")
        links = {a["href"] for a in home.select("a") if "href" in a}
        self.assertTrue({
            BASE + "lessons/everyday/first-words/",
            BASE + "lessons/hangul/",
            BASE + "stories/",
            BASE + "vocabulary/",
        }.issubset(links))

    def test_story_spreads_and_word_glosses(self):
        stories = sorted((PUBLIC / "stories").glob("*/index.html"))
        self.assertGreaterEqual(len(stories), 12)
        for path in stories:
            with self.subTest(story=path.parent.name):
                story = Page(path)
                self.assertEqual(len(story.select("section", attr="class", value="spread")), 2)
                self.assertGreaterEqual(len(story.select("details")), 2)
                self.assertGreater(len(story.words), 20)
                self.assertFalse(any(HANGUL.search(line) or "*" in line for line in story.lines))
                for word in story.words:
                    self.assertTrue(word["data-word"])
                    self.assertTrue(word["data-gloss"])
                    self.assertNotIn("*", word["data-word"])
                    self.assertEqual(word["lang"], "ko")
                for image in story.select("img"):
                    self.assertTrue(image["alt"])

    def test_each_published_word_and_headword_has_a_pronunciation(self):
        source = (PUBLIC / "spoken-hangul.mjs").read_text(encoding="utf-8")
        data = json.loads(source.partition(" = ")[2].strip().removesuffix(";"))
        for path in PUBLIC.rglob("index.html"):
            for word in Page(path).words:
                for field in ("data-word", "surface"):
                    written = " ".join(word[field].split())
                    self.assertTrue(data.get(written), f"Missing pronunciation for {written!r} in {path}")

    def test_starter_vocabulary_and_story_share_the_same_headword(self):
        lesson = Page(PUBLIC / "lessons/everyday/first-words/index.html")
        story = Page(PUBLIC / "stories/persimmon/index.html")
        for key in ("곶감", "호랑이", "아이"):
            with self.subTest(word=key):
                self.assertGreaterEqual(len([word for word in lesson.words if word["data-word"] == key]), 2)
                self.assertGreaterEqual(len([word for word in story.words if word["data-word"] == key]), 2)

    def test_lesson_sequence_connects_curriculum_groups(self):
        hangul = Page(PUBLIC / "lessons/hangul/reading/index.html")
        next_link = hangul.select("a", attr="class", value="next-page")
        self.assertEqual([a["href"] for a in next_link], [BASE + "lessons/everyday/first-words/"])
        airport = Page(PUBLIC / "lessons/travel/airport/index.html")
        next_link = airport.select("a", attr="class", value="next-page")
        self.assertEqual([a["href"] for a in next_link], [BASE + "lessons/travel/metro/"])

    def test_color_swatches_retain_their_background_and_gloss(self):
        colors = Page(PUBLIC / "lessons/everyday/colors/index.html")
        swatches = colors.select("span", attr="class", value="swatch-color")
        self.assertGreaterEqual(len(swatches), 15)
        self.assertIn("background:#bc3c36", [s["style"] for s in swatches])
        self.assertIn(("빨간색", "red"), {(w["data-word"], w["data-gloss"]) for w in colors.words})
