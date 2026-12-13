"""Generate private FD-02 review MP3s with the Eleven v4 voice chosen on the site."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from fd_02_script import CLIPS

VOICE_ID = "s7Z6uboUuE4Nd8Q2nye6"
MODEL = "eleven_v4"
LANGUAGE = "nl"
SAMPLE_RATE = 24000
DEFAULT_SPEED = 0.95
ENDPOINT = f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE_ID}?output_format=pcm_{SAMPLE_RATE}"


def synthesize(text, speed, key):
    request = Request(
        ENDPOINT,
        data=json.dumps({
            "text": text,
            "model_id": MODEL,
            "language_code": LANGUAGE,
            "voice_settings": {"speed": speed},
        }, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json", "xi-api-key": key},
    )
    limit = 60 * SAMPLE_RATE * 2  # All pilot clips are under one minute.
    try:
        with urlopen(request, timeout=60) as response:
            if response.headers.get_content_type() not in ("audio/pcm", "audio/l16", "application/octet-stream"):
                raise ValueError("ElevenLabs did not return raw PCM")
            audio = response.read(limit + 1)
    except HTTPError as error:
        hint = {
            401: "check the API key and whether your plan permits this voice",
            403: "check Text to Speech permission and whether your plan permits this voice",
            429: "check the account's quota and request limits before retrying",
        }.get(error.code, "check the request and your ElevenLabs account")
        raise ValueError(f"ElevenLabs returned HTTP {error.code}; {hint}") from error
    except (URLError, TimeoutError) as error:
        raise ValueError("ElevenLabs connection failed") from error
    if not SAMPLE_RATE * 2 * 0.12 <= len(audio) <= limit or len(audio) % 2:
        raise ValueError("ElevenLabs returned incomplete or invalid PCM")
    return audio


def generate(output, clips, speed, key):
    import numpy as np
    from audio_mp3 import LEAD_SECONDS, TAIL_SECONDS, make_mp3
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
            samples = np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768
            peak = np.max(np.abs(samples))
            if peak < 0.02:
                raise ValueError("effectively silent PCM")
            samples *= min(1.0, 0.84 / peak)
            mp3 = make_mp3(samples, SAMPLE_RATE, ffmpeg=ffmpeg)
        except (ValueError, OSError, subprocess.SubprocessError) as error:
            raise ValueError(f"{name}: {error}") from error
        filename = f"{name}.mp3"
        with (output / filename).open("xb") as file:
            file.write(mp3)
        manifest["clips"][filename] = {
            "text": text,
            "sample_rate": SAMPLE_RATE,
            "pcm_samples_before_padding": len(samples),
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
