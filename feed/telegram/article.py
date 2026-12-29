"""Full text of an article: python3 article.py URL  saves it under .articles/ and prints the path."""
import functools
import hashlib
import html
import re
import sys
from pathlib import Path

import requests

D = Path(__file__).parent / ".articles"
PMC = "https://pmc-oa-opendata.s3.amazonaws.com/{0}.{1}/{0}.{1}.txt"
AGENT = {"User-Agent": "Mozilla/5.0 (compatible; personal-reading-list)"}


def get(url):
    r = requests.get(url, timeout=40, headers=AGENT)
    r.raise_for_status()
    if "charset" not in r.headers.get("content-type", ""):
        r.encoding = "utf-8"
    return r.text


def strip(page):
    page = re.sub(r"srcdoc\s*=\s*'.*?</html>'", "", page, flags=re.DOTALL)
    page = re.sub(r"<(script|style|nav|header|footer|svg|iframe)\b.*?</\1>", "", page, flags=re.DOTALL)
    page = re.sub(r"</(p|h\d|li|div|tr)>|<br\s*/?>", "\n", page)
    page = html.unescape(re.sub(r"<[^>]+>", "", page))
    return re.sub(r"[ \t]*\n\s*", "\n", page).strip()


@functools.cache
def text(url):
    if not url.startswith("https://"):
        raise ValueError(f"not an https link: {url}")
    if m := re.search(r"PMC\d+", url):  # the site refuses bots, its open archive does not
        for version in (1, 2, 3):
            r = requests.get(PMC.format(m[0], version), timeout=40)
            if r.ok:
                r.encoding = "utf-8"
                return r.text
        raise ValueError(f"{m[0]} is not in the PMC open archive")
    if m := re.search(r"(?:huggingface\.co/papers|arxiv\.org/(?:abs|pdf|html))/(\d{4}\.\d{4,5})", url):
        try:
            return get(f"https://huggingface.co/papers/{m[1]}.md")
        except requests.HTTPError:
            return strip(get(f"https://arxiv.org/html/{m[1]}"))
    return strip(get(url))


WORDS_A_MINUTE = 200  # careful reading, partly in a second language
TAIL = re.compile(r"^[#=\s\d.]*(references|bibliography|footnotes|acknowledge?ments?|appendix\b.{0,60}"
                  r"|related (articles|posts)|author contributions|data availability.{0,20}"
                  r"|supplementary (materials?|information))\W*$", re.IGNORECASE | re.MULTILINE)
FOOTNOTES = re.compile(r"^1 [A-Z].*\n+(?=2 [A-Z])", re.MULTILINE)


def minutes(source):
    """Reading time without references and appendices, rounded because it is an estimate."""
    ends = [m.start() for m in TAIL.finditer(source) if m.start() > len(source) * 0.3]
    ends += [m.start() for m in FOOTNOTES.finditer(source) if m.start() > len(source) * 0.6]
    n = len(source[: min(ends, default=len(source))].split()) / WORDS_A_MINUTE
    return max(1, round(n)) if n < 10 else 5 * round(n / 5)


if __name__ == "__main__":
    for url in sys.argv[1:]:
        t = text(url)
        D.mkdir(exist_ok=True)
        f = D / (hashlib.sha1(url.encode()).hexdigest()[:10] + ".txt")
        f.write_text(t)
        print(f, len(t.split()), "words,", minutes(t), "minutes to read")
