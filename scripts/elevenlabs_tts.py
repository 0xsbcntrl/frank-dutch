"""Shared synthesis settings for the Dutch voice approved in FD-02."""

import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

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
    limit = 60 * SAMPLE_RATE * 2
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


def encode_pcm(pcm, ffmpeg):
    import numpy as np
    from audio_mp3 import make_mp3

    samples = np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768
    peak = np.max(np.abs(samples))
    if peak < 0.02:
        raise ValueError("effectively silent PCM")
    samples *= min(1.0, 0.84 / peak)
    return make_mp3(samples, SAMPLE_RATE, ffmpeg=ffmpeg)
