"""Галерея 3:4 и ролик 360 для карточек WB: python tools/build_wb.py tools/links_wb6.json

Порядок кадров задан вручную в PLAN, последний кадр всегда упаковка ELFINA.
Заготовки 16:10 для рич-контента складывает в lego/<артикул>/rich."""
import io
import json
import re
import sys
import time
import urllib.request
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image, ImageFilter

W, H = 1200, 1600
PLAN = {
    "11046": "cover prod e1 e2 e4 e3 e5 SEC01+SEC03 build box pack",
    "11394": "cover prod e1 e3 e4 e5 e2 SEC01+SEC03 envr build box pack",
    "31222": "cover prod e1 e3 e4 e5 e6 e2 build box pack",
    "43036": "cover prod e1 e2 e4 PRI+SEC03 envr build box pack",
    "43057": "cover prod e1 e2 e3 e4 e5 SEC01+SEC03 build box pack",
    "67003": "cover prod e1 e2 e4 envr e3 PRI+SEC01 build box pack",
}


def get(url):
    for i in range(5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            return urllib.request.urlopen(req, timeout=120).read()
        except Exception:
            if i == 4:
                raise
            time.sleep(5 * (i + 1))


def key(name):
    m = re.search(r"\d{4}x\d{4}_(\d)\.", name)
    if m:
        return "e" + m[1]
    for part, k in (("WEB_PRI", "PRI"), ("WEB_SEC01", "SEC01"), ("WEB_SEC03", "SEC03"), ("Build_crop", "build"),
                    ("Envr_crop", "envr"), ("Prod", "prod"), ("Box1", "box1"), ("Box5", "box5")):
        if part in name:
            return k
    return None


def trim(im):
    return im.crop(im.getchannel("A").point(lambda v: 255 if v > 4 else 0).getbbox())


def canvas():
    return Image.new("RGBA", (W, H), "white")


def put(c, im, x, y, w, h):
    r = min(w / im.width, h / im.height)
    im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
    c.alpha_composite(im, (x + (w - im.width) // 2, y + (h - im.height) // 2))
    return c


def on_blur(im):
    """Квадратный кадр на размытом фоне."""
    small = im.resize((400, 400))
    bg = small.crop((50, 0, 350, 400)).filter(ImageFilter.GaussianBlur(14)).resize((W, H), Image.BICUBIC)
    return put(bg, im, 0, 0, W, H)


def two(a, b, m=0):
    return put(put(canvas(), a, m, 60 + m // 2, W - 2 * m, 720), b, m, 820, W - 2 * m, 720)


def shot(step, src):
    if step == "cover":
        c = put(canvas(), trim(src["prod"]), 40, 480, W - 80, 1080)
        return put(c, trim(src["box1"]), 40, 40, 520, 420)
    if step == "prod":
        return put(canvas(), trim(src["prod"]), 60, 60, W - 120, H - 120)
    if step == "box":
        return two(trim(src["box1"]), trim(src["box5"]), 60)
    if step == "pack":
        return Image.open("tools/upakovka_elfina.jpg").convert("RGBA")
    if "+" in step:
        a, b = step.split("+")
        return two(src[a], src[b])
    return on_blur(src[step])


def one(job):
    article, links = job
    out = Path("lego", article)
    (out / "rich").mkdir(parents=True, exist_ok=True)
    src = {}
    for url, name in links:
        if name.endswith(".mp4"):
            (out / f"{article}_360.mp4").write_bytes(get(url))
        elif key(name) and key(name) not in src:
            im = Image.open(io.BytesIO(get(url)))
            im.draft("RGB", (2400, 2400))
            im = im.convert("RGBA")
            im.thumbnail((2400, 2400), Image.LANCZOS)
            src[key(name)] = im
    steps = PLAN[article].split()
    for i, step in enumerate(steps, 1):
        shot(step, src).convert("RGB").save(out / f"{i:02}.jpg", quality=88, optimize=True)
    for k in ("PRI", "SEC01", "SEC03"):
        if k in src:
            im = src[k].convert("RGB")
            im.thumbnail((1800, 1800))
            im.save(out / "rich" / f"{k}.jpg", quality=88)
    return article, len(steps)


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(one, json.load(open(sys.argv[1], encoding="utf8")).items()):
            print(*r)
