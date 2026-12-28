"""Covers: old book engravings printed black on coloured paper.

  python3 covers.py search 'owl|bat'      list engravings whose title or description matches
  python3 covers.py sheet 8-198 1-102     put candidates on one picture, covers/sheet.png
  python3 covers.py make posts/life/x.yaml   make the covers of a file and put them on covers/sheet.png

Pictures come from the Hugging Face dataset gigant/oldbookillustrations (Old Book Illustrations,
CC BY-NC 4.0). They are for personal channels and stay out of git.
"""
import concurrent.futures as cf
import io
import json
import re
import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import requests
import yaml
from PIL import Image, ImageDraw, ImageOps

W, H = 1280, 800
D = Path(__file__).parent / "covers"
API = "https://huggingface.co/api/datasets/gigant/oldbookillustrations/tree/main/data"
FILE = "https://huggingface.co/datasets/gigant/oldbookillustrations/resolve/main/"
COLUMNS = ["image_title", "info_alt", "artist_name", "book_title", "date_published"]


class Remote(io.RawIOBase):
    """A remote file read in ranges, so one picture does not need a whole 300 MB parquet file."""

    def __init__(self, url):
        self.url, self.http, self.pos = url, requests.Session(), 0
        r = self._range(0, 3)
        self.size = int(r.headers["Content-Range"].split("/")[1])

    def _range(self, a, b):
        r = self.http.get(self.url, headers={"Range": f"bytes={a}-{b}"}, timeout=60)
        r.raise_for_status()
        return r

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        self.pos = offset + (0, self.pos, self.size)[whence]
        return self.pos

    def read(self, n=-1):
        n = self.size - self.pos if n < 0 else min(n, self.size - self.pos)
        if n <= 0:
            return b""
        data = self._range(self.pos, self.pos + n - 1).content
        self.pos += len(data)
        return data

    def readinto(self, b):
        data = self.read(len(b))
        b[: len(data)] = data
        return len(data)


def files():
    names = sorted(f["path"] for f in requests.get(API, timeout=30).json())
    return [n for n in names if n.endswith(".parquet")]


def catalogue():
    cache = D / "catalogue.json"
    if not cache.exists():
        def one(k, name):
            rows = pq.ParquetFile(Remote(FILE + name)).read(columns=COLUMNS).to_pylist()
            return [{"id": f"{k}-{i}", **r} for i, r in enumerate(rows)]
        with cf.ThreadPoolExecutor(6) as pool:
            rows = [r for part in pool.map(one, *zip(*enumerate(files()))) for r in part]
        D.mkdir(exist_ok=True)
        cache.write_text(json.dumps(rows))
    return json.loads(cache.read_text())


def picture(ident):
    cache = D / "originals" / f"{ident}.jpg"
    if not cache.exists():
        k, row = map(int, ident.split("-"))
        f = pq.ParquetFile(Remote(FILE + files()[k]), buffer_size=8 << 20, pre_buffer=False)
        n = 0
        for b in f.iter_batches(batch_size=4, columns=["1600px"], use_threads=False):
            if n + b.num_rows > row:
                cache.parent.mkdir(parents=True, exist_ok=True)
                cache.write_bytes(b.column(0)[row - n].as_py()["bytes"])
                break
            n += b.num_rows
        else:
            raise ValueError(f"no engraving {ident}")
    return Image.open(cache)


def rgb(h):
    return np.array([int(h[i : i + 2], 16) for i in (1, 3, 5)])


def make(cover):
    """cover: id, paper; optional mode (fill/fit), focus 0-1, crop [l,t,r,b] 0-1, light (<1 lightens)."""
    im = ImageOps.autocontrast(picture(cover["id"]).convert("L"), cutoff=(1, 1))
    left, top, right, bottom = cover.get("crop", (0, 0, 1, 1))
    im = im.crop((int(left * im.width), int(top * im.height),
                  int(right * im.width), int(bottom * im.height)))
    if cover.get("mode", "fill") == "fit":
        im = im.crop(ImageOps.invert(im).point(lambda v: 255 if v > 60 else 0).getbbox())
        r = min(W * 0.86 / im.width, H * 0.9 / im.height)
        im = im.resize((int(im.width * r), int(im.height * r)), Image.Resampling.LANCZOS)
        page = Image.new("L", (W, H), 255)
        page.paste(im, ((W - im.width) // 2, (H - im.height) // 2))
    else:
        page = ImageOps.fit(im, (W, H), Image.Resampling.LANCZOS,
                            centering=(0.5, cover.get("focus", 0.5)))
    a = np.clip((np.asarray(page) / 255.0 - 0.04) / 0.88, 0, 1) ** cover.get("light", 1)
    a = a[..., None]
    out = Image.fromarray((rgb("#171512") * (1 - a) + rgb(cover["paper"]) * a).astype("uint8"))
    buf = io.BytesIO()
    out.save(buf, "JPEG", quality=92)
    return buf.getvalue()


def sheet(cells):
    cols = 3
    page = Image.new("RGB", (cols * 520, -(-len(cells) // cols) * 360), "white")
    for n, (label, im) in enumerate(cells):
        im = im.convert("RGB")
        im.thumbnail((500, 320))
        x, y = n % cols * 520 + 10, n // cols * 360 + 25
        page.paste(im, (x, y))
        ImageDraw.Draw(page).text((x, y - 16), label, fill="black")
    D.mkdir(exist_ok=True)
    page.save(D / "sheet.png")
    print(D / "sheet.png")


if __name__ == "__main__":
    what, *args = sys.argv[1:] or ["help"]
    if what == "search":
        hits = [x for x in catalogue()
                if re.search(args[0], f"{x['image_title']} {x['info_alt']}", re.IGNORECASE)]
        for x in hits[:80]:
            print(x["id"], x["image_title"], "|", (x["info_alt"] or "")[:110], "|",
                  x["artist_name"], "|", x["date_published"])
        print(len(hits), "found")
    elif what == "sheet":
        sheet([(i, picture(i)) for i in args])
    elif what == "make":
        posts = yaml.safe_load(Path(args[0]).read_text())
        sheet([(p["cover"]["id"], Image.open(io.BytesIO(make(p["cover"])))) for p in posts])
    else:
        print(__doc__)
