"""Фото 3:4, баннеры и ролики 360 для карточек OZON: python tools/build_media.py tools/links_old.json"""
import json
import os
import re
import sys
import time
import urllib.request
from concurrent.futures import ProcessPoolExecutor

from PIL import Image, ImageFilter

W, H = 1200, 1600
CACHE = "/tmp/lego"


def get(url, path):
    for i in range(5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            data = urllib.request.urlopen(req, timeout=120).read()
            with open(path, "wb") as f:
                f.write(data)
            return
        except Exception:
            if i == 4:
                raise
            time.sleep(5 * (i + 1))


def trim(im):
    return im.crop(im.getchannel("A").point(lambda v: 255 if v > 4 else 0).getbbox())


def put(c, im, x, y, w, h):
    r = min(w / im.width, h / im.height)
    im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
    c.alpha_composite(im, (x + (w - im.width) // 2, y + (h - im.height) // 2))
    return c


def canvas():
    return Image.new("RGBA", (W, H), "white")


def blur(im):
    """Квадратный кадр на размытом фоне."""
    s = max(H / im.width, H / im.height)
    bg = im.resize((round(im.width * s), round(im.height * s)))
    x, y = (bg.width - W) // 2, (bg.height - H) // 2
    bg = bg.crop((x, y, x + W, y + H)).filter(ImageFilter.GaussianBlur(50))
    return put(bg, im, 0, 0, W, H)


def two(a, b, m=0):
    return put(put(canvas(), a, m, 60 + m // 2, W - 2 * m, 720), b, m, 820, W - 2 * m, 720)


def banner(im):
    s = max(1200 / im.width, 675 / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x, y = (im.width - 1200) // 2, (im.height - 675) // 2
    c = Image.new("RGBA", (1200, 675), "white")
    c.alpha_composite(im.crop((x, y, x + 1200, y + 675)))
    return c


def one(args):
    a, links = args
    d = f"{CACHE}/{a}"
    os.makedirs(d, exist_ok=True)
    out = f"lego/{a}"
    os.makedirs(out, exist_ok=True)
    files, bad = {}, []
    for i, (url, name) in enumerate(links):
        m = re.search(r"\d{4}x\d{4}_(\d)\.", name)
        key = f"e{m[1]}" if m else re.sub(r"^(\d{5}_)+", "", name)
        video = name.endswith(".mp4")
        path = f"{out}/{a}_360.mp4" if video else f"{d}/{i}.webp"
        try:
            get(url, path)
            if not video:
                files.setdefault(key, path)
        except Exception as e:
            bad.append(f"{name}: {e}")

    def op(*keys):
        for k in keys:
            for n, p in files.items():
                if n.startswith(k):
                    return Image.open(p).convert("RGBA")

    pr, pri = op("Prod"), op("WEB_PRI", "PRI_image")
    sec = op("WEB_SEC03", "WEB_SEC01")
    b1, b5 = op("Box1"), op("Box5")
    shots = []
    if pr and b1:
        c = put(canvas(), trim(pr), 40, 480, W - 80, 1080)
        shots.append(put(c, trim(b1), 40, 40, 520, 420))
    if pr:
        shots.append(put(canvas(), trim(pr), 60, 60, W - 120, H - 120))
    if not shots and b1:
        shots.append(put(canvas(), trim(b1), 60, 60, W - 120, H - 120))
    shots += [blur(x) for x in (op("e1"), op("e4")) if x]
    if pri and sec:
        shots.append(two(pri, sec))
    elif pri or sec:
        shots.append(put(canvas(), pri or sec, 0, 0, W, H))
    e5 = op("e5")
    if e5:
        shots.append(blur(e5))
    boxes = two(trim(b1), trim(b5), 60) if b1 and b5 else None
    want = 7 - bool(boxes)
    used_sec01 = not any(n.startswith("WEB_SEC03") for n in files)
    pool = ["e3", "e2", "e6"] + ([] if used_sec01 else ["WEB_SEC01"])
    pool += [n for n in files if n.startswith("Lifestyle")] + ["Box4", "Box2", "Box6"]
    for k in pool:
        if len(shots) >= want:
            break
        x = op(k)
        if x:
            shots.append(put(canvas(), trim(x), 60, 60, W - 120, H - 120) if k.startswith("Box") else blur(x))
    if boxes:
        shots.append(boxes)
    shots.append(Image.open("ozon/upakovka_elfina.jpg").convert("RGBA"))
    for i, s in enumerate(shots, 1):
        s.convert("RGB").save(f"{out}/{i:02}.jpg", quality=85, optimize=True)
    src = pri or op("e2", "e1", "Lifestyle") or pr or b1
    banner(src).convert("RGB").save(f"ozon/{a}_banner.jpg", quality=92)
    return a, len(shots), os.path.exists(f"{out}/{a}_360.mp4"), bool(pri), bad


if __name__ == "__main__":
    links = json.load(open(sys.argv[1], encoding="utf8"))
    with ProcessPoolExecutor(4) as ex:
        res = list(ex.map(one, links.items()))
    for a, n, video, pri, bad in res:
        if n != 8 or not video or not pri or bad:
            print(a, "фото", n, "видео", video, "баннер из основного кадра", pri, bad)
    print("наборов", len(res))
