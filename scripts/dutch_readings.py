"""Collect Dutch reading keys and build/check the browser's editorial hint index."""

import argparse
from collections import defaultdict
from html.parser import HTMLParser
import json
from pathlib import Path
import re

from study_key import normalize_study_text as normalize


class StudyPage(HTMLParser):
    def __init__(self):
        super().__init__()
        self.language = None
        self.study_language = None
        self.keys = defaultdict(set)
        self.senses = set()
        self.capture = None

    def add(self, kind, text):
        key = normalize(text or "")
        if not key:
            raise ValueError(f"Empty {kind} reading key")
        self.keys[kind].add(key)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "html":
            self.language = attrs.get("lang", "").lower()
        if tag == "main":
            self.study_language = attrs.get("data-study-language") or self.study_language
        if self.study_language != "nl":
            return
        if tag == "button" and "data-word" in attrs:
            self.add("lemma", attrs["data-word"])
            gloss = normalize(attrs.get("data-gloss-key") or "")
            if not gloss:
                raise ValueError("Missing English gloss key for popup")
            self.senses.add((normalize(attrs["data-word"]), gloss))
            self.capture = (tag, "surface", [])
        if tag == "button" and "data-say" in attrs:
            kind = "lesson phrase or answer" if attrs.get("data-audio-library") == "examples" else "sound"
            self.add(kind, attrs["data-say"])
        if tag == "p" and "recall-answer" in attrs.get("class", "").split():
            self.capture = (tag, "recall answer", [])
        if tag == "audio" and "data-passage" in attrs:
            for line in attrs["data-passage"].split("\n"):
                self.add("story line", line)
        for attribute, kind in (("data-phrase-pronunciation", "phrase hint"),
                                ("data-story-pronunciation", "story hint"),
                                ("data-sound-pronunciation", "sound hint")):
            if attribute in attrs:
                self.add(kind, attrs[attribute])

    def handle_data(self, text):
        if self.capture:
            self.capture[2].append(text)

    def handle_endtag(self, tag):
        if self.capture and self.capture[0] == tag:
            _, kind, chunks = self.capture
            self.add(kind, "".join(chunks))
            self.capture = None


def collect_uses(site, catalog, allow_legacy=False):
    keys = defaultdict(set)
    pages = defaultdict(dict)
    senses = set()
    study_languages = set()
    paths = sorted(site.rglob("*.html"))
    if not paths:
        raise ValueError(f"No HTML found in {site}; build the site first.")
    for path in paths:
        page = StudyPage()
        try:
            page.feed(path.read_text(encoding="utf-8"))
            page.close()
            for text_kind, hint_kind in (("sound", "sound hint"), ("story line", "story hint"),
                                         ("lesson phrase or answer", "phrase hint")):
                if page.keys.get(text_kind) != page.keys.get(hint_kind):
                    raise ValueError(f"{text_kind} and {hint_kind} keys must match")
            if not page.keys.get("recall answer", set()) <= page.keys.get("lesson phrase or answer", set()):
                raise ValueError("Recall answer is missing a matching Listen button")
        except ValueError as error:
            raise ValueError(f"{path}: {error}") from error
        if page.study_language:
            study_languages.add(page.study_language)
        if not (page.keys or page.senses):
            continue
        route = path.relative_to(site).as_posix().removeprefix("pt-br/")
        pages[route][page.language] = (page.keys, page.senses)
        senses.update(page.senses)
        for kind, values in page.keys.items():
            for key in values:
                keys[key].add((kind, path.relative_to(site).as_posix()))
    if not pages:
        if allow_legacy and study_languages == {"ko"}:
            return {}
        raise ValueError(f"No Dutch reading keys found in {site}.")
    for route, locales in sorted(pages.items()):
        if set(locales) != {"en", "pt-br"} or locales["en"] != locales["pt-br"]:
            raise ValueError(f"Dutch reading keys or popup senses differ between EN and pt-BR: {route}")

    for lemma, gloss in sorted(senses):
        groups = [rule["examples"] for rule in catalog["senses"].get(lemma, []) if gloss in rule["match"]]
        if len(groups) != 1 or not groups[0]:
            raise ValueError(f"Missing or ambiguous popup examples for {lemma!r} / {gloss!r}")
    for lemma, rules in catalog["senses"].items():
        for rule in rules:
            for gloss in rule["match"]:
                for row in rule["examples"]:
                    keys[normalize(row[0])].add(("popup example", f"{lemma} / {gloss} · EN and pt-BR"))
    for lemma, rows in catalog["words"].items():
        for row in rows:
            keys[normalize(row[0])].add(("popup default", f"{lemma} · EN and pt-BR"))
    return keys


def collect(site, catalog, allow_legacy=False):
    uses = collect_uses(site, catalog, allow_legacy)
    return {key: sorted(f"{kind} · {location}" for kind, location in uses[key]) for key in sorted(uses)}


def index_readings(rows):
    readings = {}
    for row in rows:
        written = row["written"]
        key = normalize(written)
        hint = row.get("hint", "")
        if not key or key in readings:
            raise ValueError(f"Empty or duplicate normalized reading key: {written!r}")
        # The approved stress marking writes sentence-initial Eén as ÉÉN.
        spellings = (key, re.sub(r"\bEén\b", "Één", key))
        if not hint or hint != normalize(hint) or hint.lower().replace("-", "") not in {
            spelling.lower().replace("-", "") for spelling in spellings
        }:
            raise ValueError(f"Hint must preserve Dutch spelling (except stress and syllable breaks): {written!r}")
        if "cue" in row and (set(row["cue"]) != {"en", "pt-br"} or not all(
            isinstance(text, str) and normalize(text) for text in row["cue"].values()
        )):
            raise ValueError(f"Cue must be provided in EN and pt-BR: {written!r}")
        if "synthesis" in row and (set(row["synthesis"]) != {"text", "reason"} or not all(
            isinstance(text, str) and normalize(text) for text in row["synthesis"].values()
        )):
            raise ValueError(f"Synthesis exception needs text and a reason: {written!r}")
        if set(row) - {"written", "hint", "cue", "synthesis"}:
            raise ValueError(f"Unknown editorial field: {written!r}")
        readings[key] = row
    return readings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, required=True)
    parser.add_argument("--catalog", type=Path, default=Path("static/word-examples.json"))
    parser.add_argument("--authored", type=Path, default=Path("data/pronunciations.json"))
    parser.add_argument("--output", type=Path, default=Path("static/dutch-readings.mjs"))
    parser.add_argument("--only-used", action="store_true", help="omit hints outside the rendered corpus")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--collect", type=Path, metavar="REPORT", help="list normalized keys and where they appear")
    mode.add_argument("--build", action="store_true", help="write the browser index after checking coverage")
    mode.add_argument("--check", action="store_true", help="fail on a missing hint or stale browser index")
    parser.add_argument("--allow-legacy-site", action="store_true", help="allow the interim Korean production build; do not use for the Dutch release")
    args = parser.parse_args()

    try:
        catalog = json.loads(args.catalog.read_text(encoding="utf-8"))
        keys = collect(args.site, catalog, args.allow_legacy_site and args.check)
        if args.collect:
            args.collect.write_text(json.dumps(keys, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            return
        readings = index_readings(json.loads(args.authored.read_text(encoding="utf-8")))
        missing = [f"{key!r}: {', '.join(uses)}" for key, uses in keys.items() if key not in readings]
        if missing:
            raise ValueError("Missing Dutch hints:\n" + "\n".join(missing))
        if args.only_used:
            readings = {key: readings[key] for key in keys}
        output = "// Generated by scripts/build-pronunciations.py.\nexport const dutchReadings = " + json.dumps(
            readings, ensure_ascii=False, sort_keys=True, indent=2
        ) + ";\n"
        if args.build:
            args.output.write_text(output, encoding="utf-8")
        elif args.output.read_text(encoding="utf-8") != output:
            raise ValueError(f"Stale browser index: {args.output}. Run --build.")
        print(f"Validated {len(keys)} Dutch reading keys." if keys else "No Dutch study pages in the legacy build.")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        parser.exit(1, f"{error}\n")
