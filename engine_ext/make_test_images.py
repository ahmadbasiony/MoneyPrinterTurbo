"""Make 4 simple portrait picture cards for testing the video engine (no internet needed).

Usage: python engine_ext/make_test_images.py <output_folder>
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SIZE = (1080, 1920)
CARDS = [
    ("Camels", (194, 120, 40), (60, 30, 10)),
    ("Desert", (250, 200, 90), (200, 80, 20)),
    ("Water", (40, 160, 230), (10, 40, 110)),
    ("Speed", (230, 60, 90), (60, 10, 70)),
]


def vertical_gradient(top, bottom):
    # Build a 1-pixel-wide column, then stretch it: fast, no per-pixel loop.
    h = SIZE[1]
    column = Image.new("RGB", (1, h))
    column.putdata([
        tuple(int(top[c] + (bottom[c] - top[c]) * y / (h - 1)) for c in range(3))
        for y in range(h)
    ])
    return column.resize(SIZE)


def load_font():
    try:
        return ImageFont.truetype("arialbd.ttf", 140)
    except OSError:
        return ImageFont.load_default(size=140)


def main():
    if len(sys.argv) != 2:
        sys.exit("Usage: python make_test_images.py <output_folder>")
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    font = load_font()
    for i, (text, top, bottom) in enumerate(CARDS, start=1):
        img = vertical_gradient(top, bottom)
        draw = ImageDraw.Draw(img)
        left, top_, right, bottom_ = draw.textbbox((0, 0), text, font=font, stroke_width=6)
        pos = ((SIZE[0] - (right - left)) // 2 - left, (SIZE[1] - (bottom_ - top_)) // 2 - top_)
        draw.text(pos, text, font=font, fill="white", stroke_width=6, stroke_fill="black")
        path = out / f"{i:02d}_{text.lower()}.png"
        img.save(path)
        print(path)


if __name__ == "__main__":
    main()
