"""Tiny local Kokoro voice server that MoneyPrinterTurbo can talk to.

It reuses Clip Studio's Kokoro model files (no new download) and speaks the
OpenAI "/v1/audio/speech" format, which MoneyPrinterTurbo's [kokoro] provider uses.
Only listens on 127.0.0.1, so nothing outside this PC can reach it.

Run with Clip Studio's venv (it already has kokoro-onnx):
  "..\\Clip Studio\\.venv\\Scripts\\python.exe" engine_ext\\kokoro_server.py ^
      --model "..\\Clip Studio\\models\\kokoro-v1.0.onnx" --voices "..\\Clip Studio\\models\\voices-v1.0.bin"
"""
from __future__ import annotations

import argparse
import io
import json
import re
import subprocess
import sys
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

HOST = "127.0.0.1"
MAX_BODY = 200_000
MAX_CHARS = 20_000
DEFAULT_VOICE = "af_heart"
PAUSE_S = 0.18

KOKORO: Kokoro | None = None
VOICES: list[str] = []
LOCK = threading.Lock()


def synthesize(text: str, voice: str, speed: float) -> bytes:
    """Speak text sentence by sentence (Kokoro sounds best on short parts); return WAV bytes."""
    lang = "en-gb" if voice.startswith("b") else "en-us"
    parts = [p.strip() for p in re.split(r"(?<=[.!?])\s+|\n+", text) if p.strip()]
    audio, sr = [], 24000
    with LOCK:
        for part in parts:
            samples, sr = KOKORO.create(part, voice=voice, speed=speed, lang=lang)
            audio += [samples, np.zeros(int(sr * PAUSE_S), dtype=np.float32)]
    buf = io.BytesIO()
    sf.write(buf, np.concatenate(audio), sr, format="WAV")
    return buf.getvalue()


def wav_to_mp3(wav: bytes) -> bytes:
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "wav", "-i", "pipe:0",
           "-codec:a", "libmp3lame", "-b:a", "192k", "-f", "mp3", "pipe:1"]
    return subprocess.run(cmd, input=wav, capture_output=True, check=True).stdout


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: bytes, content_type: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, obj) -> None:
        self._send(code, json.dumps(obj).encode(), "application/json")

    def log_message(self, fmt, *args):
        print(f"[kokoro] {self.command} {self.path} -> {args[1] if len(args) > 1 else ''}", file=sys.stderr)

    def do_GET(self):
        if self.path == "/v1/audio/voices":
            return self._json(200, {"voices": sorted(VOICES)})
        if self.path == "/health":
            return self._json(200, {"ok": True})
        return self._json(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/v1/audio/speech":
            return self._json(404, {"error": "not found"})
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            return self._json(411, {"error": "length required"})
        if length <= 0 or length > MAX_BODY:
            return self._json(413, {"error": "body too large or empty"})
        try:
            req = json.loads(self.rfile.read(length))
            if not isinstance(req, dict):
                raise ValueError
        except ValueError:
            return self._json(400, {"error": "bad json"})

        text = req.get("input")
        if not isinstance(text, str) or not text.strip() or len(text) > MAX_CHARS:
            return self._json(400, {"error": "input must be 1-20000 characters"})
        voice = req.get("voice") or DEFAULT_VOICE
        if voice not in VOICES:
            return self._json(400, {"error": "unknown voice"})
        try:
            speed = min(2.0, max(0.5, float(req.get("speed", 1.0) or 1.0)))
        except (TypeError, ValueError):
            return self._json(400, {"error": "bad speed"})

        try:
            wav = synthesize(text, voice, speed)
            if req.get("response_format") == "wav":
                return self._send(200, wav, "audio/wav")
            return self._send(200, wav_to_mp3(wav), "audio/mpeg")
        except Exception:
            traceback.print_exc()
            return self._json(500, {"error": "synthesis failed"})


def main() -> None:
    global KOKORO, VOICES
    ap = argparse.ArgumentParser(description="Local Kokoro TTS server (OpenAI-compatible)")
    ap.add_argument("--model", required=True)
    ap.add_argument("--voices", required=True)
    ap.add_argument("--port", type=int, default=8880)
    args = ap.parse_args()
    KOKORO = Kokoro(args.model, args.voices)
    VOICES = list(KOKORO.get_voices())
    server = ThreadingHTTPServer((HOST, args.port), Handler)
    print(f"Kokoro server ready on http://{HOST}:{args.port}/v1 ({len(VOICES)} voices)", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
