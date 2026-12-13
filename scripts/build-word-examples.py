"""Build the Dutch popup catalog from rendered word buttons and editorial examples."""

import argparse
import json
from html.parser import HTMLParser
from pathlib import Path
import unicodedata

from study_key import normalize_study_text as normalize


class WordButtons(HTMLParser):
    def __init__(self):
        super().__init__()
        self.keys = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag != "button" or "data-word" not in attrs:
            return
        lemma = normalize(attrs["data-word"] or "")
        gloss = normalize(attrs.get("data-gloss-key") or "")
        if not lemma or not gloss:
            raise ValueError(f"{lemma!r} / {gloss!r}: popup requires data-word and data-gloss-key")
        self.keys.add((lemma, gloss))


def word_character(char):
    # Keep this boundary in sync with targetIndex in static/word-examples.mjs.
    return bool(char) and (unicodedata.category(char)[0] in "LMN" or char in "_'’-‐‑")


def contains_target(phrase, target):
    start = phrase.find(target)
    while start != -1:
        end = start + len(target)
        if (not start or not word_character(phrase[start - 1])) and (
            end == len(phrase) or not word_character(phrase[end])
        ):
            return True
        start = phrase.find(target, start + 1)
    return False


def validate_examples(lemma, gloss, rows):
    key = f"{lemma!r} / {gloss!r}"
    if rows is None:
        raise ValueError(f"{key}: no examples for this sense")
    if not isinstance(rows, list) or not 2 <= len(rows) <= 3:
        raise ValueError(f"{key}: expected two or three examples")
    seen = set()
    examples = []
    for number, row in enumerate(rows, 1):
        label = f"{key}, example {number}"
        if not isinstance(row, list) or len(row) != 4 or not all(
            isinstance(value, str) and normalize(value) for value in row
        ):
            raise ValueError(f"{label}: expected Dutch phrase, English meaning, target and Brazilian Portuguese meaning")
        phrase, english, target, portuguese = row
        text = normalize(phrase)
        if len(text) > 80 or len(phrase.splitlines()) != 1:
            raise ValueError(f"{label}: expected a single short phrase (at most 80 characters)")
        identity = text.rstrip(".!?…").casefold()
        if identity in seen:
            raise ValueError(f"{label}: duplicate phrase {phrase!r}")
        if not contains_target(phrase, target):
            raise ValueError(f"{label}: target {target!r} is not a whole form in {phrase!r}")
        seen.add(identity)
        examples.append([phrase, english, target, "site", portuguese])
    return examples


def build_catalog(site, authored):
    buttons = WordButtons()
    for path in sorted(site.rglob("*.html")):
        try:
            buttons.feed(path.read_text(encoding="utf-8"))
            buttons.close()
        except ValueError as error:
            raise ValueError(f"{path}: {error}") from error
        buttons.reset()
    if not buttons.keys:
        raise ValueError(f"No popup buttons found in {site}; build the site first.")

    if not isinstance(authored, dict):
        raise ValueError("Expected an object of editorial examples keyed by lemma.")
    words, senses = {}, {}
    for lemma, gloss in sorted(buttons.keys):
        choices = authored.get(lemma, {})
        if not isinstance(choices, dict):
            raise ValueError(f"{lemma!r} / {gloss!r}: expected examples keyed by English gloss")
        examples = validate_examples(lemma, gloss, choices.get(gloss))
        words.setdefault(lemma, examples)
        senses.setdefault(lemma, []).append({"match": [gloss], "examples": examples})
    return {"words": words, "senses": senses}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, default=Path("public"))
    parser.add_argument("--authored", type=Path, default=Path("data/word-examples.json"))
    parser.add_argument("--output", type=Path, default=Path("static/word-examples.json"))
    args = parser.parse_args()

    try:
        authored = json.loads(args.authored.read_text(encoding="utf-8"))
        catalog = build_catalog(args.site, authored)
        args.output.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(f"{len(catalog['words'])} headwords, {sum(map(len, catalog['senses'].values()))} senses.")


if __name__ == "__main__":
    main()
