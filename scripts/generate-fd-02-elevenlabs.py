"""Generate private FD-02 review MP3s with the Eleven v4 voice chosen on the site."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess

from elevenlabs_tts import DEFAULT_SPEED, LANGUAGE, MODEL, SAMPLE_RATE, VOICE_ID, encode_pcm, synthesize
from fd_02_script import CLIPS


def generate(output, clips, speed, key):
    from audio_mp3 import LEAD_SECONDS, TAIL_SECONDS
    from imageio_ffmpeg import get_ffmpeg_exe, get_ffmpeg_version

    ffmpeg = get_ffmpeg_exe()
    manifest = {
        "provider": "ElevenLabs REST v1",
        "model": MODEL,
        "voice_id": VOICE_ID,
        "language": LANGUAGE,
        "speed": speed,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "lead_ms": round(LEAD_SECONDS * 1000),
        "tail_ms": round(TAIL_SECONDS * 1000),
        "ffmpeg": get_ffmpeg_version(),
        "clips": {},
    }
    output.mkdir(parents=True, exist_ok=True)
    with (output / "manifest.json").open("x", encoding="utf-8") as file:
        file.write(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    for name, text in clips.items():
        try:
            pcm = synthesize(text, speed, key)
            mp3 = encode_pcm(pcm, ffmpeg)
        except (ValueError, OSError, subprocess.SubprocessError) as error:
            raise ValueError(f"{name}: {error}") from error
        filename = f"{name}.mp3"
        with (output / filename).open("xb") as file:
            file.write(mp3)
        manifest["clips"][filename] = {
            "text": text,
            "sample_rate": SAMPLE_RATE,
            "pcm_samples_before_padding": len(pcm) // 2,
            "mp3_sha256": sha256(mp3).hexdigest(),
        }
        # Save each finished clip before the next paid request.
        temporary = output / "manifest.tmp"
        temporary.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temporary.replace(output / "manifest.json")
    print(f"Wrote {len(clips)} ElevenLabs review clips to {output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new or empty folder for review clips")
    parser.add_argument("--clip", choices=CLIPS, action="append", help="repeat to select clips; default: all")
    parser.add_argument("--speed", type=float, default=DEFAULT_SPEED, help="default: 0.95; use 1 for the original pace")
    parser.add_argument("--dry-run", action="store_true", help="show requests without a key or API calls")
    args = parser.parse_args()
    if not 0.70 <= args.speed <= 1:
        parser.error("--speed must be between 0.70 and 1")
    clips = {name: CLIPS[name] for name in dict.fromkeys(args.clip or CLIPS)}
    if args.dry_run:
        print(f"{MODEL} / {VOICE_ID} ({LANGUAGE}, {args.speed:g}): {len(clips)} requests, "
              f"{sum(len(text) for text in clips.values())} text characters total")
        for name, text in clips.items():
            print(f"{name}: {text}")
        return
    if args.output.exists() and (not args.output.is_dir() or any(args.output.iterdir())):
        parser.error("output must be a new or empty directory")
    key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not key:
        parser.error("set ELEVENLABS_API_KEY in this terminal before generating audio")
    try:
        generate(args.output, clips, args.speed, key)
    except (ImportError, ValueError, OSError, subprocess.SubprocessError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    main()
