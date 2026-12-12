"""Collect the strings for pt-BR and render the localized Hugo content."""

import argparse
import json
from pathlib import Path
import re

SHORTCODE = re.compile(r"{{<\s*(/)?([\w-]+)(.*?)\s*>}}")
PROTECTED = re.compile(r"[가-힣ㄱ-ㅣᄀ-ᇿ]+|https?://[^\s)]+")
PLACEHOLDER = re.compile(r"⟦(\d+)⟧")
ENGLISH = re.compile(r"[A-Za-z]")


def read_args(value):
    args = []
    decoder = json.JSONDecoder()
    while value.strip():
        value = value.lstrip()
        argument, end = decoder.raw_decode(value)
        args.append(argument)
        value = value[end:]
    return args


class Portuguese:
    def __init__(self, translations):
        self.translations = translations
        self.keys = set()
        self.glosses = {}
        self.missing = set()

    def string(self, value):
        leading = value[:len(value) - len(value.lstrip())]
        trailing = value[len(value.rstrip()):]
        text = value.strip()
        if not text or text in {"Frank Korean", "KBS World"}:
            return value
        tokens = []

        def keep(match):
            tokens.append(match[0])
            return f"⟦{len(tokens) - 1}⟧"

        masked = PROTECTED.sub(keep, text)
        if not ENGLISH.search(masked):
            return value
        self.keys.add(masked)
        localized = self.translations.get(masked, masked)
        if masked not in self.translations:
            self.missing.add(masked)
        expected = sorted(PLACEHOLDER.findall(masked))
        if sorted(PLACEHOLDER.findall(localized)) != expected:
            raise ValueError(f"Placeholders changed for {masked!r}: {localized!r}")
        return leading + PLACEHOLDER.sub(lambda match: tokens[int(match[1])], localized) + trailing

    def inline(self, line):
        tokens = []

        def keep(match):
            tokens.append(self.shortcode(match))
            return f"@@{len(tokens) - 1}@@"

        masked = SHORTCODE.sub(keep, line)
        if masked.startswith("|") and masked.endswith("|"):
            masked = "|".join(self.string(cell) if ENGLISH.search(cell) else cell for cell in masked.split("|"))
        else:
            masked = self.string(masked)
        pattern = re.compile(r"@@(\d+)@@")
        found = sorted(pattern.findall(masked))
        if found != sorted(map(str, range(len(tokens)))):
            raise ValueError(f"Shortcode markers changed for {line!r}: {masked!r}")
        return pattern.sub(lambda match: tokens[int(match[1])], masked)

    def gloss(self, source):
        result = self.string(source)
        self.glosses[source] = result
        return result

    def korean(self, line):
        output = []
        for token in line.split("|"):
            parts = token.split("~")
            if len(parts) == 2:
                parts.insert(1, "")
            output.append("~".join([*parts[:2], self.gloss(parts[2]), parts[2]]))
        return "|".join(output)

    def shortcode(self, match):
        closing, name, raw = match.groups()
        if closing or name in {"blocks", "compass", "notebook", "relref"}:
            return match[0]
        args = read_args(raw)
        if name == "w":
            surface, english, *lemma = args
            args = [surface, self.gloss(english), lemma[0] if lemma else "", english]
        elif name == "example":
            args = [self.korean(args[0]), self.string(args[1])]
        elif name == "recall":
            prompt, answer, *notes = args
            args = [self.string(prompt), answer, *(self.string(note) for note in notes)]
        elif name in {"sound", "scene"} and len(args) == 2:
            args[1] = self.string(args[1])
        elif name in {"swatch", "mix"}:
            rows = []
            for item in args[0].split("|"):
                hex_color, word, english = item.split("~")
                rows.append("~".join((hex_color, word, self.gloss(english), english)))
            args[0] = "|".join(rows)
        return "{{< " + name + " " + " ".join(json.dumps(arg, ensure_ascii=False) for arg in args) + " >}}"

    def page(self, value):
        lines = value.splitlines()
        front_matter = bool(lines and lines[0] == "---")
        korean_scene = False
        output = []
        for index, line in enumerate(lines):
            if front_matter and line == "---":
                front_matter = index == 0
            elif front_matter:
                key, _, source = line.partition(":")
                if key in {"title", "description", "image_alt", "age", "content_note"}:
                    source = source.strip()
                    if source.startswith('"'):
                        source = json.loads(source)
                    line = f"{key}: {json.dumps(self.string(source), ensure_ascii=False)}"
            elif line.startswith("{{< scene "):
                korean_scene = True
                line = self.inline(line)
            elif korean_scene:
                if line == "---":
                    korean_scene = False
                elif line.strip():
                    line = self.korean(line)
            else:
                # Keep Markdown list and heading prefixes fixed.
                prefix = re.match(r"^(?:#+ |- |\d+\. )", line)
                if prefix:
                    line = prefix[0] + self.inline(line[len(prefix[0]):])
                else:
                    line = self.inline(line)
            output.append(line)
        return "\n".join(output).rstrip() + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", type=Path)
    parser.add_argument("--translations", type=Path, default=Path("data/pt-br-translations.json"))
    args = parser.parse_args()
    translations = json.loads(args.translations.read_text(encoding="utf-8")) if args.translations.is_file() else {}
    localizer = Portuguese({} if args.collect else translations)
    source = Path("content")
    pages = {path.relative_to(source): localizer.page(path.read_text(encoding="utf-8")) for path in source.rglob("*.md")}

    catalog = json.loads(Path("static/word-examples.json").read_text(encoding="utf-8"))
    groups = list(catalog["words"].values())
    groups.extend(rule["examples"] for rules in catalog["senses"].values() for rule in rules)
    for text in {row[1] for rows in groups for row in rows}:
        localizer.gloss(text)

    reference_source = Path("data/references.yaml").read_text(encoding="utf-8")
    references = set(re.findall(r"^  (?:title|publisher|note|embed_note): (.+)$", reference_source, re.M))
    template_glosses = {"I or me, casual", "block with ㅁ and ㅗ", "door", "north", "south", "east", "west"}
    reference_text = {text: localizer.string(text) for text in references | template_glosses}
    for text in template_glosses:
        localizer.gloss(text)

    if args.collect:
        args.collect.write_text(json.dumps(sorted(localizer.keys), ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Collected {len(localizer.keys)} strings")
        return
    if localizer.missing:
        raise ValueError(f"Missing {len(localizer.missing)} translations: {sorted(localizer.missing)[:6]}")
    for path, contents in pages.items():
        target = Path("content-pt-br") / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(contents, encoding="utf-8")
    for path, value in [(Path("static/pt-br-glosses.json"), localizer.glosses), (Path("data/pt-br-copy.json"), reference_text)]:
        path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
