"""Исходники LEGO для сборки карточек: python tools/fetch_sources.py links.json out

Кадры ужимает до 2000 px по длинной стороне (PNG с прозрачностью или JPEG), ролики кладёт как есть."""
import io
import json
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image


def get(url):
    for i in range(5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            return urllib.request.urlopen(req, timeout=120).read()
        except Exception:
            if i == 4:
                raise
            time.sleep(5 * (i + 1))


def one(job):
    out, article, url, name = job
    d = Path(out, article)
    d.mkdir(parents=True, exist_ok=True)
    data = get(url)
    if name.endswith(".mp4"):
        (d / f"{article}_360.mp4").write_bytes(data)
        return f"{name} {len(data)}"
    im = Image.open(io.BytesIO(data))
    size = im.size
    alpha = im.mode in ("RGBA", "LA", "P") and im.convert("RGBA").getchannel("A").getextrema()[0] < 255
    im = im.convert("RGBA" if alpha else "RGB")
    im.thumbnail((2000, 2000), Image.LANCZOS)
    stem = name.rsplit(".", 1)[0]
    if alpha:
        im.save(d / f"{stem}.png")
    else:
        im.save(d / f"{stem}.jpg", quality=92)
    return f"{name} {size}"


if __name__ == "__main__":
    links = json.load(open(sys.argv[1], encoding="utf8"))
    jobs = [(sys.argv[2], a, u, n) for a, items in links.items() for u, n in items]
    with ThreadPoolExecutor(4) as ex:
        for line in ex.map(one, jobs):
            print(line)
