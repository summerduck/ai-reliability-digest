"""Full text of an article: python3 article.py URL  saves it under .articles/ and prints the path."""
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


if __name__ == "__main__":
    for url in sys.argv[1:]:
        t = text(url)
        D.mkdir(exist_ok=True)
        f = D / (hashlib.sha1(url.encode()).hexdigest()[:10] + ".txt")
        f.write_text(t)
        print(f, len(t.split()), "words")
