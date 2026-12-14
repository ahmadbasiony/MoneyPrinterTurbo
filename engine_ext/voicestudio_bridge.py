"""Bridge: lets MoneyPrinterTurbo speak with your Voice Studio voices.

Voice Studio must be open (its backend listens on 127.0.0.1:3900).
This bridge speaks the OpenAI "/v1/audio/speech" format on 127.0.0.1:8881 and
forwards each script to Voice Studio's /generate with the chosen voice profile.
Voice names are your Voice Studio profile names in lowercase with "_",
e.g. "The Storyteller" -> "the_storyteller".

Run (standard library only, any Python 3.12):
  python engine_ext\\voicestudio_bridge.py
"""
import argparse
import http.server
import io
import json
import re
import subprocess
import sys
import traceback
import urllib.request
import uuid
import wave

upstream = "http://127.0.0.1:3900"
MAX_BODY = 200_000
MAX_CHARS = 20_000


def slug(name):
    s = re.sub(r"[^a-z0-9]+", "_", str(name).lower())
    return s.strip("_")


def fetch_profiles():
    with urllib.request.urlopen(f"{upstream}/profiles", timeout=10) as resp:
        data = json.loads(resp.read())
    profiles = data["profiles"] if isinstance(data, dict) and "profiles" in data else data
    return {slug(p["name"]): p["id"] for p in profiles}


def multipart(fields):
    boundary = uuid.uuid4().hex
    lines = []
    for key, value in fields.items():
        lines += [f"--{boundary}", f'Content-Disposition: form-data; name="{key}"', "", value]
    lines += [f"--{boundary}--", ""]
    return "\r\n".join(lines).encode("utf-8"), f"multipart/form-data; boundary={boundary}"


def generate(text, profile_id, speed):
    body, ctype = multipart({"text": text, "profile_id": profile_id, "language": "English", "speed": str(speed)})
    req = urllib.request.Request(f"{upstream}/generate", data=body, headers={"Content-Type": ctype}, method="POST")
    with urllib.request.urlopen(req, timeout=600) as resp:
        if resp.getcode() != 200:
            raise RuntimeError(f"Voice Studio returned HTTP {resp.getcode()}")
        return resp.read()


CHUNK_CHARS = 180  # Voice Studio stops after about 16 s of speech, so send short pieces


def chunks(text):
    """Split text into pieces of whole sentences, each about CHUNK_CHARS or less."""
    parts, cur = [], ""
    for sent in re.split(r"(?<=[.!?])\s+", text.strip()):
        if cur and len(cur) + 1 + len(sent) > CHUNK_CHARS:
            parts.append(cur)
            cur = sent
        else:
            cur = f"{cur} {sent}".strip()
    if cur:
        parts.append(cur)
    return parts


def join_wavs(wavs, gap_s=0.12, tail_s=0.5):
    """Join WAV pieces (same format) with a short pause between them and a pause at the end."""
    out = io.BytesIO()
    with wave.open(io.BytesIO(wavs[0])) as first:
        params = first.getparams()
    frame = params.sampwidth * params.nchannels
    silence = lambda secs: bytes(int(params.framerate * secs) * frame)
    with wave.open(out, "wb") as w:
        w.setparams(params)
        for i, data in enumerate(wavs):
            with wave.open(io.BytesIO(data)) as r:
                if (r.getframerate(), r.getsampwidth(), r.getnchannels()) != (params.framerate, params.sampwidth, params.nchannels):
                    raise RuntimeError("Voice Studio returned pieces in different audio formats")
                if i:
                    w.writeframes(silence(gap_s))
                w.writeframes(r.readframes(r.getnframes()))
        w.writeframes(silence(tail_s))  # so the last word is never clipped
    return out.getvalue()


def speak(text, profile_id, speed):
    return join_wavs([generate(t, profile_id, speed) for t in chunks(text)])


def wav_to_mp3(wav):
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "wav", "-i", "pipe:0",
           "-codec:a", "libmp3lame", "-b:a", "192k", "-f", "mp3", "pipe:1"]
    return subprocess.run(cmd, input=wav, capture_output=True, check=True).stdout


class Handler(http.server.BaseHTTPRequestHandler):
    def _send(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code, obj):
        self._send(code, json.dumps(obj).encode(), "application/json")

    def log_message(self, fmt, *args):
        print(f"[voicestudio-bridge] {self.command} {self.path} {args[1] if len(args) > 1 else ''}", file=sys.stderr)

    def do_GET(self):
        if self.path == "/v1/audio/voices":
            try:
                return self._json(200, {"voices": sorted(fetch_profiles())})
            except Exception:
                return self._json(502, {"error": "voice studio not reachable"})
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
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                raise ValueError
        except ValueError:
            return self._json(400, {"error": "bad json"})

        text = data.get("input")
        if not isinstance(text, str) or not text.strip() or len(text) > MAX_CHARS:
            return self._json(400, {"error": "input must be 1-20000 characters"})
        voice = data.get("voice")
        if not isinstance(voice, str) or not voice.strip():
            return self._json(400, {"error": "voice required"})
        voice = re.sub(r"-(?:Female|Male)$", "", voice.strip())
        try:
            speed = min(2.0, max(0.5, float(data.get("speed", 1.0) or 1.0)))
        except (TypeError, ValueError):
            return self._json(400, {"error": "bad speed"})

        try:
            profile_id = fetch_profiles().get(slug(voice))
        except Exception:
            traceback.print_exc()
            return self._json(502, {"error": "voice studio not reachable"})
        if not profile_id:
            return self._json(400, {"error": "unknown voice"})
        try:
            wav = speak(text, profile_id, speed)
            if data.get("response_format") == "wav":
                return self._send(200, wav, "audio/wav")
            return self._send(200, wav_to_mp3(wav), "audio/mpeg")
        except Exception:
            traceback.print_exc()
            return self._json(502, {"error": "voice studio failed"})


def main():
    global upstream
    ap = argparse.ArgumentParser(description="OpenAI-compatible bridge to Voice Studio")
    ap.add_argument("--port", type=int, default=8881)
    ap.add_argument("--upstream", default=upstream)
    args = ap.parse_args()
    upstream = args.upstream.rstrip("/")
    server = http.server.ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"Voice Studio bridge ready on http://127.0.0.1:{args.port}/v1", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
