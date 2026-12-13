"""Assemble exact Dutch story scripts from archived, full-line study recordings."""

import argparse
from collections import defaultdict
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
FD02 = ROOT / "docs/adr/fd-02-elevenlabs/manifest.json"


class PassagePage(HTMLParser):
    def __init__(self):
        super().__init__()
        self.language = None
        self.passages = []

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "html":
            self.language = attrs.get("lang", "").lower()
        if tag != "audio" or "data-passage-audio" not in attrs:
            return
        script, revision = attrs["data-passage"], attrs["data-passage-revision"]
        fingerprint = sha256(f"{revision}\n{script}".encode()).hexdigest()[:20]
        expected = f"audio/passages/{fingerprint}.mp3"
        if (not re.fullmatch(r"[a-z0-9][a-z0-9-]*", revision) or not all(script.split("\n"))
                or attrs["data-passage-audio"] != expected
                or ("src" in attrs and not attrs["src"].endswith("/" + expected))):
            raise ValueError(f"Invalid passage audio contract for {script!r}")
        self.passages.append((revision, fingerprint + ".mp3", script))


def plan_passages(site):
    stories = defaultdict(dict)
    for path in sorted(site.rglob("*.html")):
        page = PassagePage()
        page.feed(path.read_text(encoding="utf-8"))
        page.close()
        if page.passages:
            route = path.relative_to(site).as_posix().removeprefix("pt-br/")
            stories[route][page.language] = page.passages
    if not stories:
        raise ValueError(f"No Dutch story passages found in {site}")
    plan = {}
    for route, locales in stories.items():
        if set(locales) != {"en", "pt-br"} or locales["en"] != locales["pt-br"]:
            raise ValueError(f"Passage scripts or order differ between EN and pt-BR: {route}")
        for revision, filename, script in locales["en"]:
            if plan.setdefault(filename, (revision, script)) != (revision, script):
                raise ValueError(f"Passage fingerprint collision: {filename}")
    return plan


def read_recordings(manifest_path, manifest, scripts):
    if (manifest["language"], manifest["lead_ms"], manifest["tail_ms"]) != ("nl", 75, 270):
        raise ValueError("Expected Dutch study recordings with the study lead and tail")
    wanted = {line for script in scripts for line in script.split("\n")}
    recordings = {}
    for filename, row in manifest["clips"].items():
        text = row["text"]
        if text not in wanted:
            continue
        if Path(filename).name != filename or text in recordings:
            raise ValueError(f"Invalid or duplicate recording for {text!r}")
        clip = (manifest_path.parent / filename).read_bytes()
        # FD-02's encoder writes tag-free 120-byte frames (24 kHz mono, 40 kb/s),
        # so joining complete files keeps the approved audio and pauses intact.
        if (not clip or len(clip) % 120 or row["sample_rate"] != 24000
                or sha256(clip).hexdigest() != row["mp3_sha256"]):
            raise ValueError(f"Invalid recording for {text!r}: {filename}")
        for offset in range(0, len(clip), 120):
            header = int.from_bytes(clip[offset:offset + 4], "big")
            if header & 0xFFFEFCC0 != 0xFFF354C0 & 0xFFFEFCC0:
                raise ValueError(f"Unexpected MP3 frame format in {filename}")
        recordings[text] = clip
    if missing := wanted - recordings.keys():
        raise ValueError(f"No approved recordings for {sorted(missing)}")
    return recordings


def check_output(output, passages, ffmpeg):
    names = {path.name for path in output.glob("*.mp3")}
    if names != passages.keys():
        raise ValueError(f"Passages: missing {sorted(passages.keys() - names)}; stale {sorted(names - passages.keys())}")
    for filename, expected in passages.items():
        path = output / filename
        if path.read_bytes() != expected:
            raise ValueError(f"{filename}: MP3 does not match the ordered archived recordings")
        subprocess.run([ffmpeg, "-v", "error", "-xerror", "-err_detect", "explode",
                        "-i", str(path), "-map", "0:a:0", "-f", "null", "-"], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, required=True, help="clean bilingual Hugo collection build")
    parser.add_argument("--output", type=Path, required=True, help="new or empty audio/passages directory (or existing with --check)")
    parser.add_argument("--recordings", type=Path, action="append",
                        help="recording manifest per revision; include FD-02 explicitly when supplying multiple archives")
    parser.add_argument("--revision", help="build or check only this revision's passages")
    parser.add_argument("--check", action="store_true", help="validate existing passages instead of rebuilding")
    args = parser.parse_args()
    try:
        from imageio_ffmpeg import get_ffmpeg_exe
        ffmpeg = get_ffmpeg_exe()
        by_revision = defaultdict(dict)
        for name, (revision, script) in plan_passages(args.site).items():
            by_revision[revision][name] = script
        if args.revision:
            if args.revision not in by_revision:
                raise ValueError(f"No Dutch passages for {args.revision}")
            by_revision = {args.revision: by_revision[args.revision]}
        manifests = {}
        for path in args.recordings or [FD02]:
            manifest = json.loads(path.read_text(encoding="utf-8"))
            revision = "elevenlabs-fd02-lines-v1" if path.resolve() == FD02 else manifest["revision"]
            if revision in manifests:
                raise ValueError(f"Duplicate recordings for {revision}")
            manifests[revision] = (path, manifest)
        passages = {}
        for revision, scripts in by_revision.items():
            if revision not in manifests:
                raise ValueError(f"Recordings are for {', '.join(manifests)}, not {revision}")
            path, manifest = manifests[revision]
            clips = read_recordings(path, manifest, scripts.values())
            for name, script in scripts.items():
                passages[name] = b"".join(clips[line] for line in script.split("\n"))
        if args.check:
            check_output(args.output, passages, ffmpeg)
        else:
            if args.output.exists() and (not args.output.is_dir() or any(args.output.iterdir())):
                raise ValueError(f"Output must be new or empty: {args.output}")
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=args.output.parent) as tmp:
                staging = Path(tmp) / "passages"
                staging.mkdir()
                for name, audio in passages.items():
                    (staging / name).write_bytes(audio)
                check_output(staging, passages, ffmpeg)
                staging.rename(args.output)
        print(f"Validated {len(passages)} Dutch passages ({', '.join(sorted(by_revision))}).")
    except (ImportError, OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    main()
