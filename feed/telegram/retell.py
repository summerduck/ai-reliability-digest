"""Short illustrated retellings of long papers. They open inside Telegram as a telegra.ph page.

  python3 retell.py figures https://pmc.ncbi.nlm.nih.gov/articles/PMC123   list the paper's pictures
                                                      and draw them on pictures/sheet.png

A post's `retelling` is a list. A plain string is a paragraph; the rest are {h: heading},
{q: quote}, {list: [...]} and {img: file name, caption: ..., crop: [left, top, right, bottom]}.
Pictures come only from papers in the PMC open archive whose licence allows it.
"""
import io
import json
import re
import sys
from pathlib import Path

import requests
from PIL import Image, ImageDraw

D = Path(__file__).parent / "pictures"
BUCKET = "https://pmc-oa-opendata.s3.amazonaws.com/"
RAW = "https://raw.githubusercontent.com/summerduck/ai-reliability-digest/main/feed/telegram/pictures"
LICENCE = re.compile(r"License URL: (https?://creativecommons\.org/(?:licenses/(by(?:-nc)?(?:-sa)?)/([\d.]+)"
                     r"|publicdomain/zero/([\d.]+))/?)")
NOTE = {
    "en": ("This is a short retelling. The quotes are word for word. ", "The full article", "Pictures"),
    "be": ("Гэта кароткі пераказ. Цытаты даслоўныя. ", "Увесь артыкул", "Малюнкі"),
    "ru": ("Это короткий пересказ. Цитаты дословные. ", "Статья целиком", "Картинки"),
}


def pmc(post):
    m = re.search(r"PMC\d+", post.get("source") or post["url"])
    return m and m[0]


def licence(source):
    """(name, link) when the paper's licence lets its pictures be shown here, else None."""
    m = LICENCE.search(source)
    return m and (f"CC {m[2].upper()} {m[3]}" if m[2] else f"CC0 {m[4]}", m[1])


def pictures(post):
    return [part for part in post["retelling"] if isinstance(part, dict) and "img" in part]


def prose(post):
    """The words of the retelling without its block quotes, and those quotes."""
    words, quotes = [], []
    for part in post["retelling"]:
        if isinstance(part, str):
            words.append(part)
        elif "q" in part:
            quotes.append(part["q"])
        elif "list" in part:
            words += part["list"]
        else:
            words.append(part.get("h") or part["caption"])
    return "\n".join(words), quotes


def length(post):
    words, quotes = prose(post)
    return len(" ".join([words, *quotes]).split())


def file_name(part):
    crop = "".join(f"-{round(100 * x)}" for x in part.get("crop", ()))
    return f"{Path(part['img']).stem}{crop}.jpg"


def listing(paper):
    for version in (1, 2, 3):
        r = requests.get(BUCKET, params={"list-type": 2, "prefix": f"{paper}.{version}/"}, timeout=40)
        r.raise_for_status()
        keys = [k for k in re.findall(r"<Key>([^<]+)</Key>", r.text) if k.lower().endswith((".jpg", ".png"))]
        if keys:
            return {k.split("/")[-1]: BUCKET + k for k in keys}
    return {}


def picture(url):
    r = requests.get(url, timeout=40)
    r.raise_for_status()
    return Image.open(io.BytesIO(r.content)).convert("RGB")


def fetch(post):
    """Saves the pictures of a retelling under pictures/<paper>/."""
    have = None
    for part in pictures(post):
        to = D / pmc(post) / file_name(part)
        if to.exists():
            continue
        have = have or listing(pmc(post))
        im = picture(have[part["img"]])
        if part.get("crop"):
            a, b, c, d = part["crop"]
            im = im.crop((int(a * im.width), int(b * im.height), int(c * im.width), int(d * im.height)))
        if im.width < 600:
            im = im.resize((900, round(900 * im.height / im.width)), Image.Resampling.LANCZOS)
        to.parent.mkdir(parents=True, exist_ok=True)
        im.save(to, quality=90)


def sheet(paper):
    files = listing(paper)
    page = Image.new("RGB", (1600, 420 * ((len(files) + 3) // 4)), "white")
    for i, (name, url) in enumerate(files.items()):
        im = picture(url)
        print(name, im.width, "x", im.height)
        im.thumbnail((390, 390))
        page.paste(im, (i % 4 * 400, i // 4 * 420 + 20))
        ImageDraw.Draw(page).text((i % 4 * 400, i // 4 * 420), name, fill="black")
    D.mkdir(exist_ok=True)
    page.save(D / "sheet.png")
    print(D / "sheet.png")


def nodes(post, lang, rights):
    def tag(name, *children, **attrs):
        return {"tag": name, "children": list(children)} | ({"attrs": attrs} if attrs else {})

    out = []
    for part in post["retelling"]:
        if isinstance(part, str):
            out.append(tag("p", part))
        elif "h" in part:
            out.append(tag("h3", part["h"]))
        elif "q" in part:
            out.append(tag("blockquote", part["q"]))
        elif "list" in part:
            out.append(tag("ul", *(tag("li", x) for x in part["list"])))
        else:
            out.append(tag("figure", tag("img", src=f"{RAW}/{pmc(post)}/{file_name(part)}"),
                           tag("figcaption", part["caption"])))
    note, full, pics = NOTE[lang]
    end = [note, tag("a", full, href=post["url"]), "."]
    if rights and pictures(post):
        end += [f" {pics}: ", tag("a", rights[0], href=rights[1]), "."]
    return [*out, tag("hr"), tag("p", tag("em", *end))]


def telegraph(method, **data):
    r = requests.post(f"https://api.telegra.ph/{method}", data=data, timeout=40).json()
    if not r.get("ok"):
        raise ValueError(f"telegra.ph {method}: {r.get('error')}")
    return r["result"]


def publish(post, lang, rights, author):
    """Makes the page and returns its address. The page cannot be edited later: its key is not kept."""
    token = telegraph("createAccount", short_name="feed", author_name=author)["access_token"]
    return telegraph("createPage", access_token=token, title=post["title"][:256], author_name=author,
                     content=json.dumps(nodes(post, lang, rights), ensure_ascii=False))["url"]


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "figures" and (found := re.search(r"PMC\d+", sys.argv[2])):
        sheet(found[0])
    else:
        print(__doc__)
