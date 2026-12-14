r"""Make a video with Ahmad's default settings: just give a topic, or your own script file.

  make_video.cmd "why the Burj Khalifa is so tall"
  make_video.cmd --script-file my_script.txt --images "C:\path\to\photos"
"""
import argparse
import json
import subprocess
import sys
import tomllib
from pathlib import Path


def main():
    ROOT = Path(__file__).resolve().parent.parent

    parser = argparse.ArgumentParser(description="Make a short video with Ahmad's default settings")
    parser.add_argument("topic", nargs="?", default=None, help="what the video is about")
    parser.add_argument("--script-file", type=Path, help="text file with your own script")
    parser.add_argument("--images", type=Path, help="folder with your own images/videos (instead of Pixabay)")
    parser.add_argument("--voice", default="chatterbox:the_storyteller")
    parser.add_argument("--terms", help="stock footage search words, comma separated (e.g. 'perfume bottle, gift box')")
    parser.add_argument("--landscape", action="store_true", help="16:9 instead of 9:16")
    parser.add_argument("--rate", type=float, help="voice speed, e.g. 1.15 = 15%% faster")
    args = parser.parse_args()

    if (args.topic is None) == (args.script_file is None):
        parser.error("Give exactly one: a topic, or --script-file.")

    with open(ROOT / "config.toml", "rb") as f:
        cfg = tomllib.load(f)
    prompt = cfg.get("ui", {}).get("video_script_prompt", "")

    cmd = [
        sys.executable, str(ROOT / "cli.py"),
        "--video-language", "en",
        "--video-aspect", "16:9" if args.landscape else "9:16",
        "--bgm-type", "none",
        "--voice-name", args.voice,
        "--subtitle-display-mode", "word_by_word",
        "--subtitle-animation", "pop_spring",
        "--subtitle-position", "two_thirds_bottom",
    ]

    if args.topic is not None:
        cmd += ["--video-subject", args.topic]
        if prompt:
            cmd += ["--video-script-prompt", prompt]
    else:
        text = args.script_file.read_text(encoding="utf-8")
        cmd += ["--video-script", text, "--video-subject", text[:60]]

    if args.rate:
        cmd += ["--voice-rate", str(args.rate)]

    if args.terms:
        cmd += ["--video-terms", args.terms]

    if args.images is not None:
        if not args.images.is_dir():
            parser.error("--images must be a folder.")
        exts = {".jpg", ".jpeg", ".png", ".webp", ".mp4", ".mov"}
        files = sorted(p.resolve() for p in args.images.iterdir() if p.is_file() and p.suffix.lower() in exts)
        if not files:
            parser.error("No images or videos found in that folder.")
        cmd += ["--video-source", "local", "--video-materials", ",".join(str(p) for p in files),
                "--video-concat-mode", "sequential"]
    else:
        cmd += ["--video-source", "pixabay", "--video-concat-mode", "random"]

    print("Working... this usually takes 1 to 3 minutes.", flush=True)
    result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")

    for line in reversed(result.stdout.splitlines()):
        if line.startswith('{"task_id"'):
            try:
                res = json.loads(line).get("result", {})
            except ValueError:
                break
            if res.get("videos"):
                print("Done! Your video:")
                print(res["videos"][0])
                if res.get("script"):
                    print("\nScript (please fact-check):")
                    print(res["script"])
                return
            break

    print("Something went wrong. Last log lines:", file=sys.stderr)
    for line in (result.stderr + result.stdout).splitlines()[-30:]:
        print(line, file=sys.stderr)
    sys.exit(1)


if __name__ == "__main__":
    main()
