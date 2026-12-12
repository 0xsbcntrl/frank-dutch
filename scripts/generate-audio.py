"""Generate the site's Korean MP3 clips with Sherpa-ONNX and Mimic 3 KSS."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess

import numpy as np
import sherpa_onnx


SPEAKING_SPEED = 0.70


class ExerciseAudio(HTMLParser):
    def __init__(self):
        super().__init__()
        self.phrases = set()
        self.examples = set()
        self.passages = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "button" and (phrase := attrs.get("data-say")):
            if attrs.get("data-audio-library") == "examples":
                self.examples.add(phrase)
            else:
                self.phrases.add(phrase)
        if tag == "audio" and (script := attrs.get("data-passage")):
            name = Path(attrs["src"]).name
            if name != f"{sha256(script.encode()).hexdigest()[:20]}.mp3":
                raise ValueError(f"Invalid source fingerprint for {name}")
            self.passages[name] = script


def make_engine(voice):
    vits = sherpa_onnx.OfflineTtsVitsModelConfig(
        model=str(voice / "ko_KO-kss_low.onnx"),
        tokens=str(voice / "tokens.txt"),
        data_dir=str(voice / "espeak-ng-data"),
        noise_scale=0.0,
        noise_scale_w=0.0,
    )
    model = sherpa_onnx.OfflineTtsModelConfig(vits=vits, num_threads=1)
    config = sherpa_onnx.OfflineTtsConfig(model=model)
    return sherpa_onnx.OfflineTts(config)


def init_worker(voice):
    global engine
    engine = make_engine(voice)


def synthesize(spoken):
    # Repeating an isolated short syllable gives the voice room to say it.
    utterance = spoken.rstrip(".")
    for prompt in (f"{utterance}.", spoken, f"{utterance}, {utterance}."):
        audio = engine.generate(prompt, speed=SPEAKING_SPEED)
        samples = np.asarray(audio.samples, dtype=np.float32)
        peak = np.max(np.abs(samples), initial=0.0)
        if peak >= 0.05 and len(samples) >= audio.sample_rate * 0.12:
            samples *= min(4.0, 0.84 / peak)
            return samples, audio.sample_rate
    raise ValueError(f"No clear audio for {spoken!r}")


def make_mp3(samples, sample_rate):
    # Leave room around the signal so the first and last sounds are audible.
    samples = np.pad(samples, (round(sample_rate * 0.075), round(sample_rate * 0.27)))
    return subprocess.run(
        [
            "ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(sample_rate),
            "-ac", "1", "-i", "pipe:0", "-acodec", "libmp3lame", "-b:a", "40k",
            "-write_xing", "0", "-id3v2_version", "0", "-f", "mp3", "pipe:1",
        ],
        input=samples.astype("<f4", copy=False).tobytes(),
        capture_output=True,
        check=True,
    ).stdout


def encode(item):
    word, spoken = item
    return word, make_mp3(*synthesize(spoken))


def encode_passage(item):
    name, script = item
    rendered = [synthesize(paragraph) for paragraph in script.splitlines()]
    sample_rate = rendered[0][1]
    pause = np.zeros(round(sample_rate * 0.35), dtype=np.float32)
    samples = [chunk for audio, _ in rendered for chunk in (audio, pause)]
    return name, make_mp3(np.concatenate(samples[:-1]), sample_rate)


def scan_exercises(site):
    exercises = ExerciseAudio()
    for page in site.rglob("index.html"):
        exercises.feed(page.read_text(encoding="utf-8"))
    return exercises


def word_readings(site):
    source = (site / "spoken-hangul.mjs").read_text(encoding="utf-8")
    return json.loads(source.partition(" = ")[2].strip().removesuffix(";"))


def input_terms(site, exercises):
    words = word_readings(site)
    words.update({phrase: phrase for phrase in exercises.phrases})
    return sorted(words.items()), sorted(exercises.passages.items())


def example_terms(site, exercises):
    catalog = json.loads((site / "word-examples.json").read_text(encoding="utf-8"))
    groups = list(catalog["words"].values())
    groups.extend(rule["examples"] for rules in catalog["senses"].values() for rule in rules)
    phrases = exercises.examples | {example[0] for rows in groups for example in rows}
    readings = word_readings(site)
    return [
        (phrase, readings.get(phrase, phrase))
        for phrase in sorted({" ".join(phrase.split()) for phrase in phrases})
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("voice", type=Path)
    parser.add_argument("--site", type=Path, default=Path("public"))
    parser.add_argument("--output", type=Path, default=Path("static/audio"))
    parser.add_argument("--workers", type=int, default=6)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--passages-only", action="store_true")
    mode.add_argument("--examples-only", action="store_true")
    args = parser.parse_args()
    exercises = scan_exercises(args.site)
    with ProcessPoolExecutor(args.workers, initializer=init_worker, initargs=(args.voice.resolve(),)) as pool:
        if args.examples_only:
            write_word_packs(example_terms(args.site, exercises), args.output / "examples", pool)
            return
        terms, passages = input_terms(args.site, exercises)
        if not args.passages_only:
            write_word_packs(terms, args.output, pool)
            write_word_packs(example_terms(args.site, exercises), args.output / "examples", pool)
        directory = args.output / "passages"
        directory.mkdir(parents=True, exist_ok=True)
        if not passages:
            raise ValueError("No story passages were found. Build the site first.")
        for name, encoded in pool.map(encode_passage, passages):
            (directory / name).write_bytes(encoded)
        print(f"Wrote {len(passages)} story passages")


def write_word_packs(terms, output, pool):
    packs = [bytearray() for _ in range(64)]
    index = {}
    for count, (word, data) in enumerate(pool.map(encode, terms, chunksize=8), 1):
        bucket = sha256(word.encode()).digest()[0] % len(packs)
        pack = packs[bucket]
        index[word] = [bucket, len(pack), len(data)]
        pack.extend(data)
        if count % 200 == 0:
            print(f"Synthesized {count}/{len(terms)}", flush=True)
    output.mkdir(parents=True, exist_ok=True)
    names = []
    for number, pack in enumerate(packs):
        name = f"{number:02x}-{sha256(pack).hexdigest()[:12]}.bin"
        (output / name).write_bytes(pack)
        names.append(name)
    (output / "index.json").write_text(
        json.dumps({"packs": names, "clips": index}, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    for old_pack in output.glob("[0-9a-f][0-9a-f]*.bin"):
        if old_pack.name not in names:
            old_pack.unlink()
    print(f"Wrote {len(index)} clips across {len(packs)} packs")


if __name__ == "__main__":
    main()
