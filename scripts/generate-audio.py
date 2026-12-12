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


class ExerciseAudio(HTMLParser):
    def __init__(self):
        super().__init__()
        self.phrases = set()

    def handle_starttag(self, tag, attrs):
        if tag == "button" and (phrase := dict(attrs).get("data-say")):
            self.phrases.add(phrase)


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


def encode(item):
    word, spoken = item
    utterance = spoken.rstrip(".")
    # The voice can truncate isolated short syllables. Repeating one gives
    # the model room to produce a clear example.
    for prompt in (utterance, f"{utterance}.", f"{utterance}, {utterance}."):
        audio = engine.generate(prompt, speed=0.88)
        samples = np.asarray(audio.samples, dtype=np.float32)
        peak = np.max(np.abs(samples), initial=0.0)
        if peak >= 0.05 and len(samples) >= audio.sample_rate * 0.12:
            break
    else:
        raise ValueError(f"No clear audio for {word!r}")
    samples *= min(4.0, 0.84 / peak)
    mp3 = subprocess.run(
        [
            "ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(audio.sample_rate),
            "-ac", "1", "-i", "pipe:0", "-acodec", "libmp3lame", "-b:a", "40k",
            "-write_xing", "0", "-id3v2_version", "0", "-f", "mp3", "pipe:1",
        ],
        input=samples.astype("<f4", copy=False).tobytes(),
        capture_output=True,
        check=True,
    ).stdout
    return word, mp3


def input_terms(site):
    source = (site / "spoken-hangul.mjs").read_text(encoding="utf-8")
    words = json.loads(source.partition(" = ")[2].strip().removesuffix(";"))
    examples = ExerciseAudio()
    for page in site.rglob("index.html"):
        examples.feed(page.read_text(encoding="utf-8"))
    words.update({phrase: phrase for phrase in examples.phrases})
    return sorted(words.items())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("voice", type=Path)
    parser.add_argument("--site", type=Path, default=Path("public"))
    parser.add_argument("--output", type=Path, default=Path("static/audio"))
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    terms = input_terms(args.site)
    packs = [bytearray() for _ in range(64)]
    index = {}
    with ProcessPoolExecutor(args.workers, initializer=init_worker, initargs=(args.voice.resolve(),)) as pool:
        for count, (word, data) in enumerate(pool.map(encode, terms, chunksize=8), 1):
            bucket = sha256(word.encode()).digest()[0] % len(packs)
            pack = packs[bucket]
            index[word] = [bucket, len(pack), len(data)]
            pack.extend(data)
            if count % 200 == 0:
                print(f"Synthesized {count}/{len(terms)}", flush=True)
    args.output.mkdir(parents=True, exist_ok=True)
    names = []
    for number, pack in enumerate(packs):
        name = f"{number:02x}-{sha256(pack).hexdigest()[:12]}.bin"
        (args.output / name).write_bytes(pack)
        names.append(name)
    (args.output / "index.json").write_text(
        json.dumps({"packs": names, "clips": index}, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    for old_pack in args.output.glob("[0-9a-f][0-9a-f]*.bin"):
        if old_pack.name not in names:
            old_pack.unlink()
    print(f"Wrote {len(index)} clips across {len(packs)} packs")


if __name__ == "__main__":
    main()
