from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import json
import re
import tomllib
import unittest

PUBLIC = Path("public")
SITE_URL = urlsplit(tomllib.loads(Path("hugo.toml").read_text(encoding="utf-8"))["baseURL"])
BASE = SITE_URL.path
HANGUL = re.compile(r"[가-힣]")


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.tags = []
        self.words = []
        self.lines = []
        self.full_lines = []
        self.answers = []
        self.word = None
        self.line = None
        self.answer = None
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append((tag, attrs))
        if tag == "p" and "korean-line" in attrs.get("class", "").split():
            self.line = ""
            self.full_line = ""
        if tag == "p" and attrs.get("class") == "recall-answer":
            self.answer = ""
        if tag == "button" and "data-word" in attrs:
            self.word = attrs
            self.words.append(attrs)
            attrs["surface"] = ""

    def handle_data(self, data):
        if self.answer is not None:
            self.answer += data
        if self.word is not None:
            self.word["surface"] += data
        if self.line is not None:
            self.full_line += data
            if self.word is None:
                self.line += data

    def handle_endtag(self, tag):
        if tag == "p" and self.answer is not None:
            self.answers.append(self.answer)
            self.answer = None
        if tag == "p" and self.line is not None:
            self.lines.append(self.line)
            self.full_lines.append(self.full_line)
            self.line = None
        if tag == "button":
            self.word = None

    def select(self, tag, *, attr=None, value=None):
        return [
            attrs for name, attrs in self.tags
            if tag == name and (attr is None or attrs.get(attr) == value)
        ]


class PublishedSite(unittest.TestCase):
    def test_reader_assets_use_content_fingerprints_in_both_languages(self):
        for locale in ("", "pt-br"):
            page = Page(PUBLIC / locale / "lessons/everyday/numbers/index.html")
            [vocabulary] = page.select("script", attr="id", value="frank-vocabulary")
            [stylesheet] = [
                link["href"] for link in page.select("link", attr="rel", value="stylesheet")
                if link["href"].startswith(BASE + "site.")
            ]
            assets = {
                "vocabulary.mjs": vocabulary["src"],
                "site.css": stylesheet,
                "audio/index.json": vocabulary["data-audio-index"],
                "audio/examples/index.json": vocabulary["data-phrase-audio-index"],
                "word-examples.json": vocabulary["data-examples"],
                "pt-br-glosses.json": vocabulary["data-glosses"],
            }
            for name, url in assets.items():
                with self.subTest(asset=name, locale=locale):
                    self.assertTrue(url.startswith(BASE))
                    versioned = PUBLIC / url.removeprefix(BASE)
                    content = versioned.read_bytes()
                    source = Path(name)
                    self.assertEqual(versioned.relative_to(PUBLIC), source.with_name(
                        f"{source.stem}.{sha256(content).hexdigest()}{source.suffix}"
                    ))
                    if name == "vocabulary.mjs":
                        self.assertNotIn(b"from \"./", content)
                    else:
                        self.assertEqual(content, (PUBLIC / name).read_bytes())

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

    def test_all_external_references_preview_in_the_same_page(self):
        reference_count = 0
        for path in PUBLIC.rglob("*.html"):
            page = Page(path)
            for link in page.select("a"):
                self.assertNotEqual(link.get("target"), "_blank", f"New-window link in {path}")
                target = urlsplit(link.get("href", ""))
                if target.scheme not in {"http", "https"} or target.netloc == SITE_URL.netloc:
                    continue
                self.assertEqual(link.get("aria-haspopup"), "dialog", f"External link in {path}")
                for field in ("data-reference", "data-publisher", "data-reference-note"):
                    self.assertTrue(link.get(field), f"Missing {field} for {target.geturl()}")
                self.assertEqual(len(page.select("dialog", attr="id", value="reference-dialog")), 1)
                reference_count += 1
        self.assertGreaterEqual(reference_count, 14)

    def test_home_links_to_first_words_hangul_and_stories(self):
        home = Page(PUBLIC / "index.html")
        links = {a["href"] for a in home.select("a") if "href" in a}
        self.assertTrue({
            BASE + "lessons/everyday/first-words/",
            BASE + "lessons/hangul/",
            BASE + "stories/",
            BASE + "vocabulary/",
        }.issubset(links))

    def test_home_has_one_fallback_card_and_a_shared_pool_of_localized_stories(self):
        pools = []
        for locale in ("", "pt-br"):
            home = Page(PUBLIC / locale / "index.html")
            [card] = home.select("section", attr="class", value="home-story")
            self.assertIn("data-home-story", card)
            choices = [tags["data-home-story-choice"] for tags in home.select("template")]
            self.assertGreaterEqual(len(set(choices)), 6)
            self.assertEqual(len(choices), len(set(choices)))
            pools.append(choices)
            for slug in choices:
                self.assertTrue((PUBLIC / locale / "stories" / slug / "index.html").is_file())
            [entry] = [attrs for attrs in home.select("script")
                       if attrs.get("src", "").startswith(BASE + "featured-story.")]
            self.assertEqual(entry["type"], "module")
        self.assertEqual(*pools)

    def test_browse_lists_every_reader_page_and_story_group(self):
        directories = ("lessons", "stories")
        expected = {BASE, BASE + "vocabulary/"}
        for directory in directories:
            expected.update(BASE + path.parent.relative_to(PUBLIC).as_posix() + "/"
                            for path in (PUBLIC / directory).rglob("index.html"))
        for page_path in ["index.html", "lessons/hangul/alphabet/index.html", "stories/persimmon/index.html"]:
            with self.subTest(page=page_path):
                page = Page(PUBLIC / page_path)
                [menu] = page.select("details", attr="class", value="browse-menu")
                self.assertNotIn("open", menu)
                links = [link for link in page.select("a") if "data-browse-page" in link]
                self.assertEqual({urlsplit(link["href"]).path for link in links}, expected)
                self.assertEqual(len([link for link in links if link.get("aria-current") == "page"]), 1)
                story_groups = {link["href"].split("#", 1)[1] for link in links if "#" in link["href"]}
                story_index = Page(PUBLIC / "stories/index.html")
                self.assertEqual(story_groups, {group["id"] for group in story_index.select(
                    "section", attr="class", value="story-group")})

    def test_story_reference_dialogs_offer_credited_embeds_or_explain_unavailability(self):
        for path in (PUBLIC / "stories").glob("*/index.html"):
            with self.subTest(story=path.parent.name):
                page = Page(path)
                [link] = [attrs for attrs in page.select("a") if attrs.get("data-reference")]
                embed = urlsplit(link.get("data-reference-embed", ""))
                if embed.netloc:
                    self.assertEqual(embed.scheme, "https")
                    self.assertTrue(link["data-embed-publisher"])
                else:
                    self.assertTrue(link["data-embed-note"])
                [frame] = page.select("iframe", attr="id", value="reference-frame")
                self.assertNotIn("src", frame)
                self.assertIn("sandbox", frame)

    def test_each_story_ends_with_a_localized_context_card_and_source(self):
        for locale, title in (("", "Behind the story"), ("pt-br", "Por trás da história")):
            for path in (PUBLIC / locale / "stories").glob("*/index.html"):
                with self.subTest(story=path):
                    page = Page(path)
                    [card] = page.select("section", attr="id", value="behind-the-story")
                    [heading] = page.select("h2", attr="id", value=card["aria-labelledby"])
                    self.assertIn(title, path.read_text(encoding="utf-8"))
                    after_spread = max(i for i, (tag, attrs) in enumerate(page.tags)
                                       if tag == "section" and attrs.get("class") == "spread")
                    card_start = page.tags.index(("section", card))
                    next_nav = next(i for i, (tag, attrs) in enumerate(page.tags)
                                    if tag == "nav" and attrs.get("class") == "series-nav")
                    self.assertLess(after_spread, card_start)
                    self.assertGreater(page.tags.index(("h2", heading)), card_start)
                    card_content = page.tags[card_start:next_nav]
                    self.assertGreaterEqual(sum(tag == "p" for tag, _ in card_content), 3)
                    [source] = [attrs for tag, attrs in card_content if tag == "a" and "data-reference" in attrs]
                    self.assertEqual(urlsplit(source["href"]).scheme, "https")
                    self.assertTrue(source.get("data-reference-embed") or source.get("data-embed-note"))

    def test_each_story_audio_player_covers_the_complete_passage(self):
        for path in (PUBLIC / "stories").glob("*/index.html"):
            page = Page(path)
            players = page.select("audio")
            self.assertEqual(len(players), 2)
            spoken = []
            for player in players:
                script = player["data-passage"]
                spoken.extend(script.splitlines())
                self.assertIn("controls", player)
                self.assertEqual(player["preload"], "none")
                name = sha256(script.encode()).hexdigest()[:20] + ".mp3"
                self.assertEqual(player["src"], BASE + "audio/passages/" + name)
                clip = (PUBLIC / "audio" / "passages" / name).read_bytes()
                self.assertGreater(len(clip), 15_000)
                self.assertEqual(clip[0], 0xFF)
                self.assertEqual(clip[1] & 0xE0, 0xE0)
            self.assertEqual(spoken, page.full_lines)

    def test_story_pronunciation_is_optional_and_covers_every_korean_line(self):
        for root in (PUBLIC, PUBLIC / "pt-br"):
            for path in (root / "stories").glob("*/index.html"):
                with self.subTest(story=path):
                    page = Page(path)
                    [toggle] = [attrs for attrs in page.select("input") if "data-show-story-pronunciation" in attrs]
                    self.assertEqual(toggle["type"], "checkbox")
                    self.assertNotIn("checked", toggle)
                    [label] = page.select("label", attr="class", value="story-pronunciation-toggle")
                    self.assertIn("hidden", label)
                    hints = [attrs for attrs in page.select("p") if "data-story-pronunciation" in attrs]
                    self.assertEqual([hint["data-story-pronunciation"] for hint in hints], page.full_lines)
                    self.assertTrue(all("hidden" in hint for hint in hints))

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

    def test_story_collection_has_nine_or_more_stories_at_each_level(self):
        catalogs = []
        for locale in ("", "pt-br"):
            page = Page(PUBLIC / locale / "stories/index.html")
            counts = {}
            catalog = []
            for tag, attrs in page.tags:
                if tag == "section" and attrs.get("class") == "story-group":
                    group = attrs["id"]
                    counts[group] = 0
                if tag == "a" and attrs.get("class") == "story-card":
                    counts[group] += 1
                    catalog.append((group, attrs["href"].rstrip("/").rsplit("/", 1)[-1]))
            self.assertEqual(list(counts), [
                "first-stories", "growing-readers", "longer-tales", "reading-classics",
            ])
            self.assertGreaterEqual(sum(counts.values()), 65)
            self.assertEqual(len(catalog), len({slug for _, slug in catalog}))
            self.assertIn(("reading-classics", "nine-cloud-dream"), catalog)
            for group, count in counts.items():
                self.assertGreaterEqual(count, 9, group)
            catalogs.append(catalog)
        self.assertEqual(*catalogs)

    def test_each_published_word_and_headword_has_a_pronunciation(self):
        source = (PUBLIC / "spoken-hangul.mjs").read_text(encoding="utf-8")
        data = json.loads(source.partition(" = ")[2].strip().removesuffix(";"))
        for path in PUBLIC.rglob("index.html"):
            for word in Page(path).words:
                for field in ("data-word", "surface"):
                    written = " ".join(word[field].split())
                    self.assertTrue(data.get(written), f"Missing pronunciation for {written!r} in {path}")

    def test_audio_packs_cover_words_and_listening_exercises(self):
        audio = PUBLIC / "audio"
        index = json.loads((audio / "index.json").read_text(encoding="utf-8"))
        packs = [(audio / name).read_bytes() for name in index["packs"]]
        clips = index["clips"]
        for path in PUBLIC.rglob("index.html"):
            page = Page(path)
            terms = {word[field] for word in page.words for field in ("data-word", "surface")}
            terms.update(
                attrs["data-say"]
                for tag, attrs in page.tags
                if tag == "button" and "data-say" in attrs and "data-audio-library" not in attrs
            )
            for term in terms:
                term = " ".join(term.split())
                self.assertIn(term, clips, f"Missing audio for {term!r} in {path}")
                bucket, start, length = clips[term]
                clip = packs[bucket][start : start + length]
                self.assertEqual(len(clip), length)
                self.assertGreater(length, 100)
                self.assertEqual(clip[0], 0xFF)
                self.assertEqual(clip[1] & 0xE0, 0xE0)

    def test_lesson_examples_and_answers_and_popup_examples_have_full_phrase_audio(self):
        catalog = json.loads((PUBLIC / "word-examples.json").read_text(encoding="utf-8"))
        audio = PUBLIC / "audio" / "examples"
        index = json.loads((audio / "index.json").read_text(encoding="utf-8"))
        packs = [(audio / name).read_bytes() for name in index["packs"]]
        headwords = {
            word["data-word"]
            for path in PUBLIC.rglob("index.html")
            for word in Page(path).words
        }
        self.assertEqual(set(catalog["words"]), headwords)
        source = (PUBLIC / "phrase-hangul.mjs").read_text(encoding="utf-8")
        readings = json.loads(source.partition(" = ")[2].strip().removesuffix(";"))
        phrases = set()
        for language in (PUBLIC, PUBLIC / "pt-br"):
            for path in (language / "lessons").rglob("index.html"):
                page = Page(path)
                spoken = [attrs["data-say"] for attrs in page.select("button", attr="data-audio-library", value="examples")]
                hints = [attrs["data-phrase-pronunciation"] for attrs in page.select("p") if "data-phrase-pronunciation" in attrs]
                self.assertCountEqual(spoken, page.full_lines + page.answers, path)
                self.assertEqual(hints, spoken, path)
                cards = page.select("details", attr="class", value="recall")
                self.assertEqual(len(cards), len(page.answers), path)
                self.assertTrue(all("open" not in card for card in cards), path)
                phrases.update(spoken)
        self.assertIn("사과 세 개 주세요.", phrases)
        groups = list(catalog["words"].values())
        groups.extend(rule["examples"] for rules in catalog["senses"].values() for rule in rules)
        for rows in groups:
            self.assertIn(len(rows), (2, 3))
            for korean, english, highlight, source in rows:
                self.assertTrue(HANGUL.search(korean))
                self.assertRegex(english, r"[A-Za-z]")
                self.assertTrue(highlight)
                self.assertIn(highlight, korean)
                self.assertIn(source, ("site", "krdict"))
                phrases.add(" ".join(korean.split()))
        story_lines = {line for path in (PUBLIC / "stories").glob("*/index.html") for line in Page(path).full_lines}
        self.assertEqual(phrases | story_lines, readings.keys())
        self.assertEqual(phrases, index["clips"].keys())
        for phrase in phrases | story_lines:
            self.assertRegex(readings[phrase], HANGUL)
        for phrase in phrases:
            bucket, start, length = index["clips"][phrase]
            clip = packs[bucket][start : start + length]
            self.assertEqual(len(clip), length)
            self.assertGreater(length, 100)
            self.assertEqual(clip[0], 0xFF)
            self.assertEqual(clip[1] & 0xE0, 0xE0)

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
        self.assertEqual([a["href"] for a in next_link], [BASE + "lessons/hangul/practice/"])
        airport = Page(PUBLIC / "lessons/travel/airport/index.html")
        next_link = airport.select("a", attr="class", value="next-page")
        self.assertEqual([a["href"] for a in next_link], [BASE + "lessons/travel/metro/"])

    def test_each_lesson_group_has_practice_in_both_languages(self):
        sections = ("hangul", "everyday", "places", "travel")
        following = ("everyday/first-words", "places/home", "travel/airport", None)
        for section, after in zip(sections, following):
            for locale in ("", "pt-br"):
                prefix = BASE + (locale + "/" if locale else "") + "lessons/"
                page = Page(PUBLIC / locale / "lessons" / section / "practice/index.html")
                self.assertGreaterEqual(len(page.answers), 8)
                links = page.select("a", attr="class", value="next-page")
                self.assertEqual([link["href"] for link in links], [prefix + after + "/"] if after else [])
                self.assertIn(prefix + section + "/practice/", [
                    link["href"] for link in page.select("a") if "data-browse-page" in link
                ])

    def test_color_swatches_retain_their_background_and_gloss(self):
        colors = Page(PUBLIC / "lessons/everyday/colors/index.html")
        swatches = colors.select("span", attr="class", value="swatch-color")
        self.assertGreaterEqual(len(swatches), 15)
        self.assertIn("background:#bc3c36", [s["style"] for s in swatches])
        self.assertIn(("빨간색", "red"), {(w["data-word"], w["data-gloss"]) for w in colors.words})

    def test_brazilian_portuguese_covers_the_full_curriculum(self):
        localized = PUBLIC / "pt-br"
        pages = [Path("index.html"), Path("vocabulary/index.html")]
        for section in ["lessons", "stories"]:
            pages.extend(path.relative_to(PUBLIC) for path in (PUBLIC / section).rglob("index.html"))
        for path in pages:
            with self.subTest(page=path):
                english = Page(PUBLIC / path)
                portuguese = Page(localized / path)
                slug = str(path.parent).removeprefix(".").strip("/")
                english_url = BASE + (slug + "/" if slug else "")
                portuguese_url = BASE + "pt-br/" + (slug + "/" if slug else "")
                for page, language, other_language, target in [
                    (english, "en", "pt-BR", portuguese_url),
                    (portuguese, "pt-br", "en", english_url),
                ]:
                    self.assertEqual(page.select("html")[0]["lang"].lower(), language)
                    [switch] = page.select("a", attr="class", value="language-switch")
                    self.assertEqual(switch["href"], target)
                    self.assertEqual(switch["hreflang"], other_language)
                self.assertEqual(portuguese.full_lines, english.full_lines)
                self.assertEqual(portuguese.answers, english.answers)
                self.assertEqual(
                    [audio["src"] for audio in portuguese.select("audio")],
                    [audio["src"] for audio in english.select("audio")],
                )
                for tag in ("table", "tr", "td", "th", "h2", "h3"):
                    self.assertEqual(len(english.select(tag)), len(portuguese.select(tag)), tag)
                self.assertEqual(
                    [(word["data-word"], word["data-gloss-key"]) for word in portuguese.words],
                    [(word["data-word"], word["data-gloss"]) for word in english.words],
                )
                for link in portuguese.select("a"):
                    if "data-browse-page" in link:
                        self.assertTrue(link["href"].startswith(BASE + "pt-br/"))

    def test_brazilian_portuguese_glosses_cover_words_and_spoken_examples(self):
        translations = json.loads((PUBLIC / "pt-br-glosses.json").read_text(encoding="utf-8"))
        for path in (PUBLIC / "pt-br").rglob("index.html"):
            for word in Page(path).words:
                self.assertEqual(translations[word["data-gloss-key"]], word["data-gloss"])
        catalog = json.loads((PUBLIC / "word-examples.json").read_text(encoding="utf-8"))
        groups = list(catalog["words"].values())
        groups.extend(rule["examples"] for rules in catalog["senses"].values() for rule in rules)
        for rows in groups:
            for _, english, _, _ in rows:
                self.assertTrue(translations[english])
        self.assertEqual(translations["home or house"], "casa ou lar")
        first_sentence = catalog["words"]["집"][0][1]
        self.assertEqual(translations[first_sentence], "Vou para casa.")
