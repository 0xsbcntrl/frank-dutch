"""Encode mono study clips with padding around the synthesized signal."""

import subprocess

import numpy as np

LEAD_SECONDS = 0.075
TAIL_SECONDS = 0.27


def make_mp3(samples, sample_rate, ffmpeg="ffmpeg"):
    samples = np.pad(samples, (round(sample_rate * LEAD_SECONDS), round(sample_rate * TAIL_SECONDS)))
    return subprocess.run(
        [
            ffmpeg, "-v", "error", "-f", "f32le", "-ar", str(sample_rate),
            "-ac", "1", "-i", "pipe:0", "-acodec", "libmp3lame", "-b:a", "40k",
            "-write_xing", "0", "-id3v2_version", "0", "-f", "mp3", "pipe:1",
        ],
        input=samples.astype("<f4", copy=False).tobytes(),
        stdout=subprocess.PIPE,
        check=True,
    ).stdout
