import io
import json
from email.message import Message
from hashlib import sha256
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
SCRIPT = SCRIPTS / "generate-fd-02-elevenlabs.py"
with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
    backend = runpy.run_path(str(SCRIPT))
synthesize = backend["synthesize"]


def reply(pcm, content_type="audio/pcm"):
    response = io.BytesIO(pcm)
    response.headers = Message()
    response.headers["Content-Type"] = content_type
    return response


class ElevenLabsPilot(unittest.TestCase):
    def test_archive_matches_pilot_script_and_manifest(self):
        samples = SCRIPTS.parent / "docs" / "adr" / "fd-02-elevenlabs"
        manifest = json.loads((samples / "manifest.json").read_text(encoding="utf-8"))
        clips = {f"{name}.mp3": text for name, text in backend["CLIPS"].items()}
        self.assertEqual({path.name for path in samples.glob("*.mp3")}, clips.keys())
        self.assertEqual({name: clip["text"] for name, clip in manifest["clips"].items()}, clips)
        self.assertEqual(manifest["voice_id"], backend["VOICE_ID"])
        self.assertEqual(manifest["model"], backend["MODEL"])
        self.assertEqual(manifest["speed"], backend["DEFAULT_SPEED"])
        for name, clip in manifest["clips"].items():
            with self.subTest(clip=name):
                self.assertEqual(sha256((samples / name).read_bytes()).hexdigest(), clip["mp3_sha256"])

    def test_sends_chosen_voice_and_verbatim_dutch(self):
        audio = b"\x00\x1c" * 4000

        def request(url, timeout):
            self.assertEqual(url.full_url, "https://api.elevenlabs.io/v1/text-to-speech/s7Z6uboUuE4Nd8Q2nye6?output_format=pcm_24000")
            self.assertEqual(url.get_method(), "POST")
            self.assertEqual(url.get_header("Xi-api-key"), "test-key")
            self.assertEqual(json.loads(url.data), {
                "text": "Eén huis blijft staan.", "model_id": "eleven_v4",
                "language_code": "nl", "voice_settings": {"speed": 0.95},
            })
            return reply(audio)

        with patch.dict(synthesize.__globals__, {"urlopen": request}):
            self.assertEqual(synthesize("Eén huis blijft staan.", 0.95, "test-key"), audio)

    def test_rejects_non_audio_and_incomplete_pcm(self):
        for response, error in ((reply(b"{}", "application/json"), "raw PCM"),
                                (reply(b"\0" * 8001), "invalid PCM")):
            with patch.dict(synthesize.__globals__, {"urlopen": lambda *_args, **_kw: response}):
                with self.assertRaisesRegex(ValueError, error):
                    synthesize("man", 1, "test-key")

    def test_reports_denied_voice_without_echoing_credentials(self):
        def denied(request, timeout):
            raise HTTPError(request.full_url, 403, "test-key", {}, None)

        with patch.dict(synthesize.__globals__, {"urlopen": denied}):
            with self.assertRaisesRegex(ValueError, "HTTP 403; check Text to Speech permission") as error:
                synthesize("man", 1, "test-key")
            self.assertNotIn("test-key", str(error.exception))

    def test_dry_run_selects_only_requested_clips(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "clips"
            result = subprocess.run(
                [sys.executable, str(SCRIPT), str(output), "--dry-run", "--clip", "man", "--clip", "maan"],
                check=True, text=True, capture_output=True,
            )
            self.assertIn("2 requests, 7 text characters total", result.stdout)
            self.assertTrue(result.stdout.endswith("man: man\nmaan: maan\n"))
            self.assertFalse(output.exists())
