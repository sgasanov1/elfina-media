"""Контактные листы исходников для отбора кадров: python tools/contact_sheets.py out sheets"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

S, COLS = 480, 5
src, dst = Path(sys.argv[1]), Path(sys.argv[2])
dst.mkdir(exist_ok=True)
for d in sorted(p for p in src.iterdir() if p.is_dir()):
    files = sorted(f for f in d.iterdir() if f.suffix in (".jpg", ".png"))
    rows = -(-len(files) // COLS)
    sheet = Image.new("RGB", (S * COLS, (S + 24) * rows), "white")
    draw = ImageDraw.Draw(sheet)
    for i, f in enumerate(files):
        im = Image.open(f).convert("RGBA")
        size = im.size
        im.thumbnail((S - 6, S - 6))
        x, y = i % COLS * S, i // COLS * (S + 24)
        sheet.paste(im, (x, y + 24), im)
        draw.text((x + 4, y + 6), f"{f.name[6:]} {size}", fill="red")
    sheet.save(dst / f"{d.name}.jpg", quality=80)
