r"""Make a product Short with 100% AI visuals (free, on this PC).

Steps: AI images of the product (SDXL in ComfyUI) -> slow zoom/pan clips -> engine adds
voice + captions -> on-screen "#ad . Amazon affiliate link . AI visuals" label.

Start ComfyUI first (engine_ext\start_comfyui.cmd), then:

  python ai_product_video.py --script-file my_script.txt --product "pink jelly face mask in a plain pink pouch"
  python ai_product_video.py --script-file my_script.txt --prompts-file my_scenes.txt

--product  : what the product LOOKS like, in words (colour, shape, material). No brand names.
--prompts-file : optional, one image prompt per line (overrides the built-in scene list).

Re-running is cheap: images that already exist are kept. Delete one image to remake just that one.
Rules: never feed Amazon photos, never put brand names or logos in prompts.
"""
import argparse
import random
import subprocess
import sys
from argparse import Namespace
from pathlib import Path

import ai_clips

HERE = Path(__file__).resolve().parent
FONT = HERE.parent / "resource" / "fonts" / "BeVietnamPro-Bold.ttf"
LABEL = "#ad · Amazon affiliate link · AI visuals"

SCENES = [
    "{p}, professional product photo on a white marble bathroom counter, soft morning window light, shallow depth of field",
    "extreme close-up macro shot of {p}, glossy texture detail, soft studio lighting",
    "{p}, top-down flat lay on soft pastel fabric with fresh flowers and water droplets",
    "{p} on a wooden bedside table at night, warm lamp glow, cozy bedroom in the background, bokeh",
    "{p}, minimal studio shot on a pastel background with soft shadows, centered, clean composition",
]
STYLE = ", plain unlabelled packaging, no text, vertical composition"
MOTIONS = ["zoom_in", "pan_right", "zoom_out", "pan_up", "pan_left"]


def ken_burns(image: Path, out: Path, seconds: float, motion: str, fps: int = 30) -> None:
    """Still image -> 1080x1920 clip with slow camera motion (ffmpeg zoompan)."""
    f = round(seconds * fps)
    cx, cy = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    moves = {
        "zoom_in": (f"1+0.25*on/{f}", cx, cy),
        "zoom_out": (f"1.25-0.25*on/{f}", cx, cy),
        "pan_left": ("1.2", f"(iw-iw/zoom)*(1-on/{f})", cy),
        "pan_right": ("1.2", f"(iw-iw/zoom)*on/{f}", cy),
        "pan_up": ("1.2", cx, f"(ih-ih/zoom)*(1-on/{f})"),
        # ends exactly where "zoom_in" starts (zoom 1.0), so a replay flows on seamlessly
        "loop_back": (f"1.12-0.12*on/{f}", cx, cy),
    }
    if motion not in moves:
        raise ValueError(f"unknown motion: {motion}")
    z, x, y = moves[motion]
    # upscale first so the slow zoom doesn't jitter
    vf = (f"scale=2160:3840:flags=lanczos,zoompan=z='{z}':x='{x}':y='{y}':d={f}:s=1080x1920:fps={fps},"
          "format=yuv420p")
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(image), "-vf", vf, "-frames:v", str(f),
           "-c:v", "libx264", "-crf", "18", "-preset", "medium", str(out)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr)


def ff_path(path: Path) -> str:
    """Path written so ffmpeg filters accept it (forward slashes, escaped drive colon)."""
    return str(path).replace("\\", "/").replace(":", "\\:")


def wrap(text: str, width: int = 20) -> str:
    lines, cur = [], ""
    for word in text.split():
        if cur and len(cur) + 1 + len(word) > width:
            lines.append(cur)
            cur = word
        else:
            cur = f"{cur} {word}".strip()
    return "\n".join(lines + [cur])


def add_label(src: Path, dst: Path, hook: str | None = None, hook_s: float = 2.5) -> None:
    font = ff_path(FONT)
    vf = (f"drawtext=fontfile='{font}':text='{LABEL}':fontsize=34:fontcolor=white:"
          "x=(w-text_w)/2:y=110:box=1:boxcolor=black@0.45:boxborderw=14")
    if hook:
        # big hook text for the first seconds (read from a file so quotes/apostrophes are safe)
        hook_file = dst.parent / "hook.txt"
        hook_file.write_text(wrap(hook), encoding="utf-8")
        # sits just under the #ad label, above the captions, in its own dark box
        vf += (f",drawtext=fontfile='{font}':textfile='{ff_path(hook_file)}':fontsize=80:fontcolor=white:"
               "line_spacing=-14:text_align=C:x=(w-text_w)/2:y=200:box=1:boxcolor=black@0.6:boxborderw=26:"
               f"enable='lt(t,{hook_s})'")
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vf", vf,
                        "-c:v", "libx264", "-crf", "18", "-c:a", "copy", str(dst)], capture_output=True, text=True)
    if r.returncode:
        sys.exit("Adding the label failed:\n" + r.stderr[-800:])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--script-file", type=Path, required=True, help="the voiceover script (.txt)")
    p.add_argument("--product", help="what the product looks like, in words, no brand names")
    p.add_argument("--prompts-file", type=Path, help="one image prompt per line (instead of --product)")
    p.add_argument("--out-dir", type=Path, help="work folder (default: ai_videos\\<script name>)")
    p.add_argument("--seconds", type=float, default=2.2, help="seconds per image (default 2.2, see viral_playbook.md)")
    p.add_argument("--voice", default="chatterbox:the_storyteller")
    p.add_argument("--rate", type=float, help="voice speed, e.g. 1.15 = 15%% faster")
    p.add_argument("--seed", type=int, default=None, help="same seed = same images")
    p.add_argument("--hook", help="big on-screen text for the first seconds, e.g. 'You SLEEP in this?'")
    p.add_argument("--hook-seconds", type=float, default=2.5)
    p.add_argument("--loop", action="store_true", help="end on the first picture so the replay is seamless")
    a = p.parse_args()

    if not a.script_file.is_file():
        p.error(f"Script not found: {a.script_file}")
    if a.prompts_file:
        prompts = [ln.strip() for ln in a.prompts_file.read_text(encoding="utf-8").splitlines() if ln.strip()]
    elif a.product:
        prompts = [s.format(p=a.product) for s in SCENES]
    else:
        p.error("Give --product or --prompts-file.")
    prompts = [pr + STYLE for pr in prompts]

    out = (a.out_dir or HERE / "ai_videos" / a.script_file.stem).resolve()
    imgs, clips = out / "images", out / "clips"
    imgs.mkdir(parents=True, exist_ok=True)
    clips.mkdir(parents=True, exist_ok=True)
    (out / "prompts_used.txt").write_text("\n".join(prompts), encoding="utf-8")
    seed = a.seed if a.seed is not None else random.randint(0, 2**31 - 1)

    # 1) AI images
    for i, prompt in enumerate(prompts, 1):
        img = imgs / f"{i:02d}.png"
        if img.exists():
            print(f"[{i}/{len(prompts)}] keeping existing {img.name}")
            continue
        print(f"[{i}/{len(prompts)}] making image...", flush=True)
        ai_clips.make_image(Namespace(prompt=prompt, out=img, width=768, height=1344, steps=30, seed=seed + i))

    # 2) slow zoom / pan clips (old clips are rebuilt so they match the images)
    for old in clips.glob("*.mp4"):
        old.unlink()
    for i in range(len(prompts)):
        img = imgs / f"{i + 1:02d}.png"
        print(f"Moving picture {i + 1}...", flush=True)
        ken_burns(img, clips / f"{img.stem}.mp4", a.seconds, MOTIONS[i % len(MOTIONS)])

    # 3) voice + captions with the engine
    r = subprocess.run([sys.executable, str(HERE / "make_video.py"), "--script-file", str(a.script_file),
                        "--images", str(clips), "--voice", a.voice] + (["--rate", str(a.rate)] if a.rate else []),
                       capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    print(r.stdout)
    if r.returncode:
        sys.exit("The engine failed:\n" + r.stderr[-1500:])
    lines = r.stdout.splitlines()
    try:
        video = Path(lines[lines.index("Done! Your video:") + 1].strip())
    except (ValueError, IndexError):
        sys.exit("Could not find the finished video in the engine output.")

    # 4) optional loop: a short last shot that zooms back to the exact opening frame
    if a.loop:
        tail = out / "loop_tail.mp4"
        ken_burns(imgs / "01.png", tail, 0.8, "loop_back")
        looped = out / "looped.mp4"
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-i", str(tail), "-filter_complex",
                            "[1:v]fps=30,setsar=1[t];[0:v]setsar=1[m];[m][t]concat=n=2:v=1:a=0[v];[0:a]apad[a]",
                            "-map", "[v]", "-map", "[a]", "-shortest", "-c:v", "libx264", "-crf", "18",
                            "-c:a", "aac", "-b:a", "192k", str(looped)], capture_output=True, text=True)
        if r.returncode:
            sys.exit("Adding the loop failed:\n" + r.stderr[-800:])
        video = looped

    # 5) disclosure label (+ hook text)
    final = out / f"{a.script_file.stem}_ai.mp4"
    add_label(video, final, a.hook, a.hook_seconds)
    print(f"\nFinished: {final}")
    print("When posting: tick the platform's 'AI-generated content' box and start the description with the #ad line.")


if __name__ == "__main__":
    main()
