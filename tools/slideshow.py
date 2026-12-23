"""Ролик 3:4 из фото для наборов, у которых LEGO не даёт видео 360: python tools/slideshow.py

Сначала добавляет восьмое фото (крупный план) наборам, где их было семь.
Один файл идёт и как видео товара, и как видеообложка.
"""
import os
import subprocess

from PIL import Image

W, H, FPS = 1080, 1440, 25
HOLD, FADE = 65, 15  # кадров на слайд и на переход
SLIDES = {"40647": [2, 6, 3, 5], "10713": [2, 6, 3, 5], "10696": [2, 3, 4, 5], "40460": [2, 3, 5, 6]}
CLOSEUP = {"40647": (430, 20, 1180, 1020), "10713": (420, 830, 1180, 1380)}


def add_closeup(a):
    d = f"lego/{a}"
    if os.path.exists(f"{d}/08.jpg"):
        return
    im = Image.open(f"{d}/02.jpg").convert("RGB").crop(CLOSEUP[a])
    r = min(1200 / im.width, 1600 / im.height)
    im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
    c = Image.new("RGB", (1200, 1600), "white")
    c.paste(im, ((1200 - im.width) // 2, (1600 - im.height) // 2))
    os.rename(f"{d}/07.jpg", f"{d}/08.jpg")
    os.rename(f"{d}/06.jpg", f"{d}/07.jpg")
    c.save(f"{d}/06.jpg", quality=90)


def frame(im, t):
    """Плавное приближение на 6 % за время показа слайда."""
    k = 1 - 0.06 * t
    w, h = im.width * k, im.height * k
    x, y = (im.width - w) / 2, (im.height - h) / 2
    return im.resize((W, H), Image.BICUBIC, box=(x, y, x + w, y + h))


def film(a):
    ims = [Image.open(f"lego/{a}/{i:02}.jpg").convert("RGB") for i in SLIDES[a]]
    out = f"ozon/{a}_cover.mp4"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                          "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for i, im in enumerate(ims):
        for f in range(HOLD):
            x = frame(im, (f + (FADE if i else 0)) / (HOLD + FADE))
            left = HOLD - f
            if left <= FADE and i + 1 < len(ims):
                x = Image.blend(x, frame(ims[i + 1], (FADE - left) / (HOLD + FADE)), 1 - left / (FADE + 1))
            p.stdin.write(x.tobytes())
    p.stdin.close()
    assert p.wait() == 0


if __name__ == "__main__":
    for a in CLOSEUP:
        add_closeup(a)
    for a in SLIDES:
        film(a)
