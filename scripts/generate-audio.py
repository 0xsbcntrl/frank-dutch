"""Plan, build and verify Dutch study clip packs (not story narration)."""

import argparse
from collections import defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import tempfile

from dutch_readings import collect_uses, index_readings
from elevenlabs_tts import DEFAULT_SPEED, LANGUAGE, MODEL, SAMPLE_RATE, VOICE_ID, encode_pcm, synthesize

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "docs/adr/fd-02-elevenlabs"
VOICE = {"provider": "ElevenLabs REST v1", "voice_id": VOICE_ID, "model": MODEL,
         "language": LANGUAGE, "speed": DEFAULT_SPEED}
LIBRARIES = {
    "words": {"lemma", "surface", "sound"},
    "examples": {"lesson phrase or answer", "recall answer", "popup example", "popup default"},
}


def digest(data):
    return sha256(data).hexdigest()


def load(path):
    def unique(pairs):
        data = dict(pairs)
        if len(data) != len(pairs):
            raise ValueError(f"Duplicate JSON key in {path}")
        return data
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def dump(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"


def clip_plan(site, catalog, authored):
    uses = collect_uses(site, load(catalog))
    readings = index_readings(load(authored))
    missing = uses.keys() - readings.keys()
    if missing:
        raise ValueError(f"Missing Dutch readings: {sorted(missing)}")
    plan = {library: {key: readings[key].get("synthesis", {}).get("text", key)
                      for key, refs in sorted(uses.items()) if any(kind in kinds for kind, _ in refs)}
            for library, kinds in LIBRARIES.items()}
    if not all(plan.values()):
        raise ValueError("Both Dutch clip libraries must have planned entries")
    return plan


def approved_clips():
    manifest = load(PILOT / "manifest.json")
    if {key: manifest[key] for key in VOICE} != VOICE or (manifest["lead_ms"], manifest["tail_ms"]) != (75, 270):
        raise ValueError("FD-02 archive does not match approved study voice settings")
    clips = {}
    for name, row in manifest["clips"].items():
        audio = (PILOT / name).read_bytes()
        if digest(audio) != row["mp3_sha256"] or row["sample_rate"] != SAMPLE_RATE:
            raise ValueError(f"Invalid FD-02 archive clip: {name}")
        clips[row["text"]] = audio
    return clips


def seed_recordings(bundle, ffmpeg):
    """Recover recordings from a verified bundle without a private synthesis cache."""
    manifest = load(bundle / "manifest.json")["clips"]
    indexes = {library: load(library_path(bundle, library) / "index.json") for library in LIBRARIES}
    plan = {library: {key: manifest[key]["text"] for key in index["clips"]}
            for library, index in indexes.items()}
    verify_bundle(bundle, plan, ffmpeg)
    recordings = {}
    for library, index in indexes.items():
        directory = library_path(bundle, library)
        packs = [(directory / name).read_bytes() for name in index["packs"]]
        for key, (bucket, start, size) in index["clips"].items():
            text = plan[library][key]
            clip = packs[bucket][start:start + size]
            if recordings.setdefault(text, clip) != clip:
                raise ValueError(f"Conflicting recordings for {text!r} in {bundle}")
    return recordings


def get_recordings(texts, ffmpeg, *, cache=None, api_key=None, seed_bundle=None):
    recordings = approved_clips()
    if seed_bundle is not None:
        recordings = {**seed_recordings(seed_bundle, ffmpeg), **recordings}
    # Scope the synthesis cache to the voice and encoding contract, not the written lookup key.
    if cache is not None:
        cache = cache / digest(dump({**VOICE, "encoding": "mp3-24000-mono-40k-lead75-tail270-v1"}).encode())
    pending = {}
    for text in sorted(texts - recordings.keys()):
        path = cache / (digest(text.encode()) + ".mp3") if cache is not None else None
        if path is not None and path.is_file():
            recordings[text] = path.read_bytes()
        else:
            pending[text] = path
    if pending and not api_key:
        raise ValueError(f"{len(pending)} recordings not available offline: {', '.join(map(repr, pending))}")
    for number, (text, path) in enumerate(pending.items(), 1):
        try:
            audio = encode_pcm(synthesize(text, DEFAULT_SPEED, api_key), ffmpeg)
            verify_mp3(audio, ffmpeg, text)
        except (ValueError, OSError, subprocess.SubprocessError) as error:
            raise ValueError(f"{text!r}: {error}") from error
        if path is not None:
            path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
                file.write(audio)
            Path(file.name).replace(path)
        recordings[text] = audio
        print(f"Synthesized {number}/{len(pending)}: {text}", flush=True)
    return {text: recordings[text] for text in texts}


def library_path(output, library):
    return output if library == "words" else output / "examples"


def pack_name(bucket, audio):
    return f"{bucket:02x}-{digest(audio)[:12]}.bin"


def write_bundle(output, plan, recordings):
    metadata = {"voice": VOICE, "clips": {}}
    for library, clips in plan.items():
        directory = library_path(output, library)
        directory.mkdir(parents=True, exist_ok=True)
        buckets = defaultdict(list)
        for key in sorted(clips):
            buckets[sha256(key.encode()).digest()[0] % 64].append(key)
        index = {"language": LANGUAGE, "packs": [], "clips": {}}
        for bucket, keys in sorted(buckets.items()):
            pack = bytearray()
            for key in keys:
                text = clips[key]
                audio = recordings[text]
                index["clips"][key] = [len(index["packs"]), len(pack), len(audio)]
                metadata["clips"][key] = {"text": text, "sha256": digest(audio)}
                pack.extend(audio)
            name = pack_name(bucket, pack)
            (directory / name).write_bytes(pack)
            index["packs"].append(name)
        (directory / "index.json").write_text(dump(index), encoding="utf-8")
    (output / "manifest.json").write_text(dump(metadata), encoding="utf-8")


def verify_mp3(audio, ffmpeg, key):
    decoded = subprocess.run(
        [ffmpeg, "-v", "error", "-xerror", "-err_detect", "explode", "-f", "mp3", "-i", "pipe:0",
         "-map", "0:a:0", "-f", "s16le", "pipe:1"], input=audio, capture_output=True,
    )
    if decoded.returncode or not decoded.stdout:
        raise ValueError(f"Undecodable MP3 for {key!r}: {decoded.stderr.decode(errors='replace').strip()}")


def check_keys(actual, expected, label):
    missing, extra = expected.keys() - actual.keys(), actual.keys() - expected.keys()
    if missing or extra:
        raise ValueError(f"{label}: missing {sorted(missing)}; unexpected {sorted(extra)}")


def verify_bundle(output, plan, ffmpeg):
    manifest = load(output / "manifest.json")
    if manifest["voice"] != VOICE:
        raise ValueError("Audio manifest has the wrong voice settings")
    check_keys(manifest["clips"], {key: text for clips in plan.values() for key, text in clips.items()}, "Audio manifest")
    decoded = set()
    for library, clips in plan.items():
        directory = library_path(output, library)
        index = load(directory / "index.json")
        check_keys(index["clips"], clips, library)
        names = index["packs"]
        if index["language"] != LANGUAGE or not isinstance(names, list) or not names or len(set(names)) != len(names):
            raise ValueError(f"Invalid pack list or language: {library}")
        if set(names) != {file.name for file in directory.glob("*.bin")}:
            raise ValueError(f"Missing or unreferenced pack in {directory}")
        packs = [(directory / name).read_bytes() for name in names]
        for name, pack in zip(names, packs):
            if not pack or name != pack_name(int(name[:2], 16), pack):
                raise ValueError(f"Invalid pack fingerprint: {name}")
        offsets = [0] * len(packs)
        for key, text in sorted(clips.items()):
            bucket, start, size = index["clips"][key]
            if not all(type(value) is int for value in (bucket, start, size)) or not 0 <= bucket < len(packs):
                raise ValueError(f"Invalid clip position for {key!r} in {library}")
            pack = packs[bucket]
            expected_bucket = sha256(key.encode()).digest()[0] % 64
            if int(names[bucket][:2], 16) != expected_bucket or start != offsets[bucket] or size <= 0 or start + size > len(pack):
                raise ValueError(f"Invalid clip bounds for {key!r} in {library}")
            audio = pack[start:start + size]
            offsets[bucket] += size
            checksum = digest(audio)
            if manifest["clips"][key] != {"text": text, "sha256": checksum}:
                raise ValueError(f"Clip does not match the manifest for {key!r} in {library}")
            if checksum not in decoded:
                verify_mp3(audio, ffmpeg, key)
                decoded.add(checksum)
        if offsets != list(map(len, packs)):
            raise ValueError(f"Unindexed bytes in {library}")
    return sum(map(len, plan.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, required=True, help="clean bilingual Dutch Hugo build")
    parser.add_argument("--catalog", type=Path, default=ROOT / "static/word-examples.json")
    parser.add_argument("--authored", type=Path, default=ROOT / "data/pronunciations.json")
    parser.add_argument("--output", type=Path, help="new or empty audio directory (or existing bundle with --check)")
    parser.add_argument("--cache", type=Path, help="private folder for paid recordings, reusable offline")
    parser.add_argument("--seed-bundle", type=Path, help="reuse MP3 slices from a previously verified bundle")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--plan", action="store_true", help="list normalized clip keys and their synthesis text")
    mode.add_argument("--check", action="store_true", help="validate a previously generated bundle")
    mode.add_argument("--offline", action="store_true", help="build only from recorded MP3s; never call the API")
    mode.add_argument("--synthesize", action="store_true", help="use ElevenLabs for missing recordings (paid)")
    args = parser.parse_args()
    try:
        plan = clip_plan(args.site, args.catalog, args.authored)
        if args.plan:
            print(dump(plan), end="")
            return
        if args.output is None:
            parser.error("--output is required in this mode")
        from imageio_ffmpeg import get_ffmpeg_exe
        ffmpeg = get_ffmpeg_exe()
        if args.check:
            print(f"Validated {verify_bundle(args.output, plan, ffmpeg)} Dutch clip entries.")
            return
        if args.output.exists() and (not args.output.is_dir() or any(args.output.iterdir())):
            raise ValueError(f"Output must be new or empty: {args.output}")
        if args.cache and args.cache.resolve().is_relative_to(args.output.resolve()):
            raise ValueError("Keep the private recording cache outside the audio output")
        key = os.environ.get("ELEVENLABS_API_KEY", "").strip() if args.synthesize else None
        if args.synthesize and not key:
            raise ValueError("Set ELEVENLABS_API_KEY before requesting paid recordings")
        texts = {text for clips in plan.values() for text in clips.values()}
        recordings = get_recordings(texts, ffmpeg, cache=args.cache, api_key=key, seed_bundle=args.seed_bundle)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.output.parent) as tmp:
            staged = Path(tmp) / "audio"
            write_bundle(staged, plan, recordings)
            count = verify_bundle(staged, plan, ffmpeg)
            staged.rename(args.output)
        print(f"Built and validated {count} Dutch clip entries in {args.output}.")
    except (ImportError, OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    main()
