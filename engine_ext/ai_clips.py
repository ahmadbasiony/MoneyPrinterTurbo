r"""Make free AI images and video clips on this PC with ComfyUI (SDXL + Wan 2.2 5B).

Start ComfyUI first (engine_ext\start_comfyui.cmd), then for example:

  # 1) a still image (SDXL, ~1 min)
  python ai_clips.py image "pink translucent jelly face mask on a marble bathroom counter" --out mask.png
  # 2) animate that image (Wan 2.2, ~10-20 min on an 8 GB laptop GPU)
  python ai_clips.py video "a woman's hand gently picks up the pink jelly mask, soft morning light" --start-image mask.png --out mask.mp4
  # or a clip straight from text
  python ai_clips.py video "close-up of white wireless earbuds in a small charging case" --out buds.mp4

Rules for product videos: describe the product in words (never feed Amazon photos),
no brand names or logos in prompts, and label the video "AI visuals".
"""
import argparse
import json
import random
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

SERVER = "http://127.0.0.1:8188"
HERE = Path(__file__).resolve().parent
COMFY_ROOT = HERE.parent.parent / "ComfyUI"  # Software Engineer\ComfyUI
NEGATIVE = ("blurry, low quality, distorted, deformed, extra fingers, bad hands, text, letters, "
            "watermark, logo, brand name, label text, jpeg artifacts, static frame")


def comfy_dir() -> Path:
    hits = sorted(COMFY_ROOT.glob("*/ComfyUI/main.py"))
    if not hits:
        sys.exit(f"ComfyUI not found under {COMFY_ROOT}")
    return hits[0].parent


def call(path, data=None):
    req = urllib.request.Request(SERVER + path, data=json.dumps(data).encode() if data else None,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def run(graph, timeout_s):
    try:
        pid = call("/prompt", {"prompt": graph})["prompt_id"]
    except urllib.error.HTTPError as e:
        sys.exit("ComfyUI rejected the job: " + e.read().decode(errors="replace")[:800])
    except urllib.error.URLError:
        sys.exit("ComfyUI is not running. Start engine_ext\\start_comfyui.cmd and wait for it to load.")
    start = time.time()
    while time.time() - start < timeout_s:
        h = call(f"/history/{pid}").get(pid)
        if h:
            status = h.get("status", {})
            if status.get("status_str") == "error":
                msgs = [m for m in status.get("messages", []) if m[0] == "execution_error"]
                sys.exit("ComfyUI error: " + json.dumps(msgs)[:800])
            if status.get("completed"):
                imgs = []
                for out in h["outputs"].values():
                    imgs += out.get("images", [])
                return imgs, time.time() - start
        time.sleep(3)
    sys.exit(f"Timed out after {timeout_s // 60} minutes.")


def download(img, dest: Path):
    q = urllib.parse.urlencode({"filename": img["filename"], "subfolder": img["subfolder"], "type": img["type"]})
    with urllib.request.urlopen(f"{SERVER}/view?{q}", timeout=60) as r, open(dest, "wb") as f:
        shutil.copyfileobj(r, f)


def text_nodes(clip_ref, prompt):
    return {
        "pos": {"class_type": "CLIPTextEncode", "inputs": {"clip": clip_ref, "text": prompt}},
        "neg": {"class_type": "CLIPTextEncode", "inputs": {"clip": clip_ref, "text": NEGATIVE}},
    }


def make_image(a):
    g = {
        "ckpt": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "sd_xl_base_1.0.safetensors"}},
        **text_nodes(["ckpt", 1], a.prompt + ", photorealistic, natural light, sharp focus, high detail"),
        "lat": {"class_type": "EmptyLatentImage", "inputs": {"width": a.width or 768, "height": a.height or 1344, "batch_size": 1}},
        "ks": {"class_type": "KSampler", "inputs": {
            "model": ["ckpt", 0], "positive": ["pos", 0], "negative": ["neg", 0], "latent_image": ["lat", 0],
            "seed": a.seed, "steps": a.steps or 30, "cfg": 7.0, "sampler_name": "dpmpp_2m",
            "scheduler": "karras", "denoise": 1.0}},
        "dec": {"class_type": "VAEDecode", "inputs": {"samples": ["ks", 0], "vae": ["ckpt", 2]}},
        "save": {"class_type": "SaveImage", "inputs": {"images": ["dec", 0], "filename_prefix": "engine_img"}},
    }
    imgs, secs = run(g, 15 * 60)
    download(imgs[0], a.out)
    print(f"Image saved: {a.out}  ({secs:.0f} s)")


def make_video(a):
    fps = 24
    length = max(5, (round(a.seconds * fps) // 4) * 4 + 1)  # Wan needs 4n+1 frames
    g = {
        "unet": {"class_type": "UNETLoader", "inputs": {"unet_name": "wan2.2_ti2v_5B_fp16.safetensors", "weight_dtype": "default"}},
        "shift": {"class_type": "ModelSamplingSD3", "inputs": {"model": ["unet", 0], "shift": 8.0}},
        "clip": {"class_type": "CLIPLoader", "inputs": {"clip_name": "umt5_xxl_fp8_e4m3fn_scaled.safetensors", "type": "wan", "device": "default"}},
        "vae": {"class_type": "VAELoader", "inputs": {"vae_name": "wan2.2_vae.safetensors"}},
        **text_nodes(["clip", 0], a.prompt),
        "lat": {"class_type": "Wan22ImageToVideoLatent", "inputs": {
            "vae": ["vae", 0], "width": a.width or 704, "height": a.height or 1280, "length": length, "batch_size": 1}},
        "ks": {"class_type": "KSampler", "inputs": {
            "model": ["shift", 0], "positive": ["pos", 0], "negative": ["neg", 0], "latent_image": ["lat", 0],
            "seed": a.seed, "steps": a.steps or 20, "cfg": 5.0, "sampler_name": "uni_pc",
            "scheduler": "simple", "denoise": 1.0}},
        "dec": {"class_type": "VAEDecode", "inputs": {"samples": ["ks", 0], "vae": ["vae", 0]}},
        "save": {"class_type": "SaveImage", "inputs": {"images": ["dec", 0], "filename_prefix": "engine_vid"}},
    }
    if a.start_image:
        if not a.start_image.is_file():
            sys.exit(f"Start image not found: {a.start_image}")
        name = f"engine_start_{int(time.time())}{a.start_image.suffix.lower()}"
        shutil.copy(a.start_image, comfy_dir() / "input" / name)
        g["img"] = {"class_type": "LoadImage", "inputs": {"image": name}}
        g["lat"]["inputs"]["start_image"] = ["img", 0]
    print(f"Rendering {length} frames ({length / fps:.1f} s). This can take 10-30 minutes...", flush=True)
    frames, secs = run(g, 90 * 60)
    with tempfile.TemporaryDirectory() as tmp:
        for i, f in enumerate(frames):
            download(f, Path(tmp) / f"{i:05d}.png")
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", str(Path(tmp) / "%05d.png"),
                            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", str(a.out)])
        if r.returncode:
            sys.exit("ffmpeg failed to join the frames.")
    print(f"Video saved: {a.out}  ({secs / 60:.1f} min)")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("mode", choices=["image", "video"])
    p.add_argument("prompt")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--start-image", type=Path, help="video mode: animate this image")
    p.add_argument("--seconds", type=float, default=3.0, help="video length (default 3)")
    p.add_argument("--width", type=int)
    p.add_argument("--height", type=int)
    p.add_argument("--steps", type=int)
    p.add_argument("--seed", type=int, default=random.randint(0, 2**31 - 1))
    a = p.parse_args()
    a.out.parent.mkdir(parents=True, exist_ok=True)
    make_image(a) if a.mode == "image" else make_video(a)


if __name__ == "__main__":
    main()
