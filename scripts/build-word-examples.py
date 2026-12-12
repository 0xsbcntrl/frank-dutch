"""Build popup examples from written lessons, stories, and a KRDICT export."""

import argparse
from collections import defaultdict
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from zipfile import ZipFile


class WordButtons(HTMLParser):
    def __init__(self):
        super().__init__()
        self.words = defaultdict(set)
        self.forms = defaultdict(set)
        self.current = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "button" and "data-word" in attrs:
            self.current = (attrs["data-word"], attrs.get("data-gloss-key", attrs["data-gloss"]))
            self.surface = ""

    def handle_data(self, data):
        if self.current:
            self.surface += data

    def handle_endtag(self, tag):
        if tag == "button" and self.current:
            headword, gloss = self.current
            self.words[headword].add(gloss)
            self.forms[headword].add(self.surface)
            self.current = None


def decode_arguments(text):
    parser = json.JSONDecoder()
    values = []
    while text.strip():
        value, end = parser.raw_decode(text.lstrip())
        values.append(value)
        text = text.lstrip()[end:]
    return values


def curriculum(content):
    examples = defaultdict(list)

    def add(line, translation, priority):
        text, targets = [], {}
        for token in line.split("|"):
            surface, *parts = token.strip().removeprefix("*").split("~")
            form = surface.strip("“”‘’.,!?…:;·")
            key = parts[0] if len(parts) == 2 else form
            targets.setdefault(key, form)
            text.append(surface)
        korean = " ".join(text)
        for key, form in targets.items():
            examples[key].append((priority, korean, translation, form))

    for path in sorted((content / "lessons").rglob("*.md")):
        if path.parent.name == "hangul":
            continue
        for args in re.findall(r"{{< example (.*) >}}", path.read_text(encoding="utf-8")):
            add(*decode_arguments(args), priority=0)
    for path in sorted((content / "stories").glob("*.md")):
        scenes = re.findall(r"{{< scene .*? >}}\s*(.*?)\s*{{< /scene >}}", path.read_text(encoding="utf-8"), re.S)
        for scene in scenes:
            korean, english = scene.split("\n---\n")
            ko_lines, en_lines = korean.splitlines(), english.splitlines()
            if len(ko_lines) == len(en_lines):
                for ko, en in zip(ko_lines, en_lines):
                    add(ko, en, priority=3)
    return examples


def rich_text(node):
    if isinstance(node, str):
        return node
    if isinstance(node, list):
        return "".join(map(rich_text, node))
    return rich_text(node.get("content", ""))


def class_nodes(node, name):
    if isinstance(node, dict):
        if node.get("data", {}).get("class") == name:
            yield node
        yield from class_nodes(node.get("content"), name)
    elif isinstance(node, list):
        for child in node:
            yield from class_nodes(child, name)


def dictionary(archive, needed):
    entries = defaultdict(list)
    with ZipFile(archive) as bundle:
        for name in bundle.namelist():
            if not re.fullmatch(r"term_bank_\d+\.json", name):
                continue
            for row in json.loads(bundle.read(name)):
                headword = row[0]
                if headword not in needed:
                    continue
                senses = list(class_nodes(row[5], "sense"))
                for group in class_nodes(row[5], "senses"):
                    senses.extend(group["content"])
                for sense in senses:
                    english = " ".join(rich_text(node) for kind in ("lemma", "def") for node in class_nodes(sense, kind))
                    phrases = []
                    for examples in class_nodes(sense, "examples"):
                        for node in class_nodes(examples, "ex-phrases"):
                            phrases.extend(rich_text(node).split(" · "))
                        for example_list in class_nodes(examples, "ex-list"):
                            for item in example_list["content"]:
                                value = item.get("content", "")
                                if isinstance(value, str):
                                    phrases.append(value)
                                else:
                                    phrases.extend(line.strip() for line in value if isinstance(line, str) and line.strip())
                    if phrases:
                        entries[headword].append((english, phrases))
    return entries


STOP_WORDS = set("a an and as at be before by for from have in is it of on one or polite the to with used when you your someone something this that".split())


def english_keys(text):
    return {re.sub(r"(?:ing|ed|s)$", "", word) for word in re.findall(r"[a-z]{2,}", text.lower()) if word not in STOP_WORDS}


def form_in(sentence, headword, forms):
    normalized = re.findall(r"[가-힣ㄱ-ㅣ]+", sentence)
    aliases = (forms | {headword}) - {""}
    for form in sorted(aliases, key=lambda value: (-len(value), value)):
        if re.search(rf"(?<![가-힣ㄱ-ㅣ]){re.escape(form)}(?![가-힣ㄱ-ㅣ])", sentence):
            return form
    if re.fullmatch(r"[가-힣]+", headword):
        stem = headword[:-1] if headword.endswith("다") and len(headword) > 1 else headword
        for part in normalized:
            if part.startswith(stem):
                return part
    return ""


def ranked_dictionary(headword, glosses, forms, entries):
    terms = english_keys(" ".join(sorted(glosses)))
    ranked = []
    for position, (sense, phrases) in enumerate(entries):
        overlap = len(terms & english_keys(sense))
        for korean in phrases:
            korean = korean.strip()
            if not 3 <= len(korean) <= 44 or not re.fullmatch(r"[가-힣 ,.?!]+", korean):
                continue
            if len(korean.split()) < 2:
                continue
            korean = korean if korean.endswith((".", "?", "!")) else korean + "."
            form = form_in(korean, headword, forms)
            polite = korean.endswith(("요.", "요?", "니다.", "니다?"))
            # Short polite sentences come first, then short dictionary collocations.
            score = (-overlap, not bool(form), not polite, position, abs(len(korean) - 15), korean)
            ranked.append((score, korean, form))
    return [(korean, form) for _, korean, form in sorted(ranked)]


def make_catalog(words, authored, lesson_examples, entries):
    catalog = {}
    for word, glosses in sorted(words.words.items()):
        selected = []
        seen = set()

        def add(ko, en, form, source):
            identity = ko.rstrip(".?!")
            if identity not in seen:
                seen.add(identity)
                selected.append([ko, en, form, source])

        for ko, en, form in authored.get(word, []):
            add(ko, en, form, "site")
        target = max(2, min(3, len(selected)))
        existing = sorted(lesson_examples.get(word, []), key=lambda e: (e[0], len(e[1])))
        for priority, ko, en, form in existing:
            if len(selected) >= target:
                break
            if priority == 0 or len(ko) <= 55:
                add(ko, en, form, "site")
        for ko, form in ranked_dictionary(word, glosses, words.forms[word], entries.get(word, [])):
            if len(selected) >= target:
                break
            add(ko, "", form, "krdict")
        for _, ko, en, form in existing:
            if len(selected) >= target:
                break
            add(ko, en, form, "site")
        catalog[word] = selected[:3]
    return catalog


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dictionary", type=Path)
    parser.add_argument("--site", type=Path, default=Path("public"))
    parser.add_argument("--authored", type=Path, default=Path("data/word-examples.json"))
    parser.add_argument("--output", type=Path, default=Path("static/word-examples.json"))
    args = parser.parse_args()

    vocabulary = WordButtons()
    for path in args.site.rglob("index.html"):
        vocabulary.feed(path.read_text(encoding="utf-8"))
    authored = json.loads(args.authored.read_text(encoding="utf-8"))
    context = curriculum(Path("content"))
    entries = dictionary(args.dictionary, vocabulary.words)
    catalog = make_catalog(vocabulary, authored["words"], context, entries)
    missing = [word for word, examples in catalog.items() if len(examples) < 2]
    print(f"{len(catalog)} headwords, {len(missing)} have fewer than two examples.")
    for word in missing:
        print(f"{word}\t{' / '.join(sorted(vocabulary.words[word]))}\t{len(catalog[word])}")

    translations = authored.get("translations", {})
    for samples in catalog.values():
        for example in samples:
            if not example[1]:
                example[1] = translations.get(example[0], "")
    senses = {
        headword: [
            {**rule, "examples": [[*example, "site"] for example in rule["examples"]]}
            for rule in rules
        ]
        for headword, rules in authored.get("senses", {}).items()
    }
    data = {
        "words": catalog,
        "senses": senses,
        "credits": {
            "krdict": {
                "title": "Korean Learners’ Dictionary",
                "author": "National Institute of Korean Language",
                "url": "https://krdict.korean.go.kr/eng/mainAction",
                "license": "CC BY-SA 2.0 KR",
                "license_url": "https://creativecommons.org/licenses/by-sa/2.0/kr/",
                "changes": "Selected examples and English translations",
            }
        },
    }
    args.output.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
