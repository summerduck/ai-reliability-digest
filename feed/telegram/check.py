"""The gate between writing and sending: python3 check.py posts/work/2027-01-04.yaml [--drop]

A post passes when its article opens, the title and the evidence quotes are really in it, and
every number written in digits comes from it. It also writes the reading time into the
file. --drop removes the posts that fail.
"""
import copy
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import article
import retell
import yaml

import feed

MIN_WORDS = 300
LONGEST_RETOLD = 90  # minutes; the reader gets a short version, so the channel's limit does not apply


def plain(s):
    """Same letters whatever the quotes, dashes, markup or line breaks."""
    s = re.sub(r"\]\([^)]*\)", "", s)  # markdown link targets
    s = re.sub(r"[‐-―−]", "-", s)
    return re.sub(r"[^\w-]+", "", s.lower().replace("_", ""))


def numbers(s):
    """(value, decimals) of each number; '70 000', '70,000', '12,5' and '12.5' are all understood."""
    s = re.sub(r"\\,|\{,\}|[\u00a0\u202f\u2009]", " ", s)
    s = re.sub(r"(?<=\d)[ ,](?=\d{3}(?!\d))", "", s)
    s = re.sub(r"(?<=\d),(?=\d)", ".", s)
    return [(float(n), len(n.partition(".")[2])) for n in re.findall(r"\d+(?:\.\d+)?", s)]


def unsupported(post_text, source):
    have = {n for n, _ in numbers(source)}
    have |= {n * 100 for n in have if n < 1}  # 0.39 in a table, 39% in the post
    return [n for n, d in numbers(post_text)
            if not any(abs(h - n) <= 0.5 * 10**-d + 1e-9 for h in have)]


def shape(post):
    """Problems visible without opening the article."""
    bad = [f"no {k}" for k in ("url", "title", "text", "evidence", "cover") if not post.get(k)]
    if bad:
        return bad
    if not str(post["url"]).startswith("https://"):
        bad.append("link is not https")
    size = len(post["text"]) + len(post.get("quote", ""))
    if not 100 <= size <= 450:
        bad.append(f"text and quote are {size} characters, want 100-450")
    if len(feed.caption(post, post.get("retelling") and "https://telegra.ph/" + "x" * 200)) > 1024:
        bad.append("caption is over Telegram's 1024")
    if len(post["evidence"]) < 2 or any(len(q) < 40 for q in post["evidence"]):
        bad.append("want two or more evidence quotes of at least 40 characters")
    c = post["cover"]
    if not re.fullmatch(r"\d+-\d+", str(c.get("id"))):
        bad.append("cover id looks like 8-198")
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", str(c.get("paper"))):
        bad.append("cover paper is a colour like #a9c3d9")
    if c.get("mode", "fill") not in ("fill", "fit"):
        bad.append("cover mode is fill or fit")
    return bad


def retelling(post, source, flat):
    """Problems of the short version: the same checks, for a text of several screens."""
    words, quotes = retell.prose(post)
    bad = []
    if not 350 <= (n := retell.length(post)) <= 900:
        bad.append(f"the retelling is {n} words, want 350-900")
    if feed.language(words) != feed.language(post["text"]):
        bad.append("the retelling is not in the language of the article")
    bad += [f"retelling quote not in the article: {q[:70]}"
            for q in [*quotes, *re.findall(r"[“«]([^”»]+)[”»]", words)] if plain(q) not in flat]
    if lost := unsupported(words, source):
        bad.append(f"retelling numbers not in the article: {lost}")
    if not retell.pictures(post):
        bad.append("the retelling has no pictures")
    elif not (retell.pmc(post) and retell.licence(source)):
        bad.append("no open licence found for the pictures")
    if not bad:
        try:
            retell.fetch(post)
        except Exception as e:  # noqa: BLE001
            bad.append(f"cannot get the pictures: {type(e).__name__} {e}")
    return bad


def video(post, key):
    """A video stands on the paper its description links to: that paper is the post's `source`."""
    title, links = article.videos().get(key, ("", []))
    if not title:
        return ["the video is not among the latest ones of the channels in article.VIDEOS"]
    bad = [] if plain(title) == plain(post["title"]) else ["the title is not the video's title"]
    if not post.get("source") or paper(post["source"]) not in {paper(x) for x in links}:
        bad.append("source is not a link from the video's description")
    return bad


def paper(url):
    """The same address for arxiv.org and huggingface.co pages of one paper."""
    m = re.search(r"(?:huggingface\.co/papers|arxiv\.org/(?:abs|pdf|html))/(\d{4}\.\d{4,5})", url)
    return m[1] if m else url.rstrip("/")


def problems(post, taken=(), longest=60, by_needed=False):
    bad = shape(post)
    if bad:
        return bad
    if by_needed and not post.get("by"):
        bad.append("no `by`: say who published the article")
    want = feed.language(" ".join([post["title"], *post["evidence"]]))
    if (got := feed.language(post["text"])) != want:
        bad.append(f"the article is in {want}, the text is in {got}")
    if post["url"] in taken:
        bad.append("already in the channel or the queue")
    clip = article.VIDEO.match(post["url"])
    try:
        if clip:
            bad += video(post, clip[1])
        source = article.text(post.get("source") or post["url"])
    except Exception as e:  # noqa: BLE001 - any failure to read means the post cannot be checked
        return [*bad, f"cannot read the article: {e}"]
    if len(source.split()) < MIN_WORDS:
        bad.append(f"only {len(source.split())} words of the article are readable")
    flat = plain(source)
    if not clip and post.get("source") and plain(post["url"].split("doi.org/")[-1]) not in flat:
        bad.append("url and source are not the same article: the source does not name the url's DOI")
    if not clip and plain(post["title"]) not in flat:
        bad.append("the title is not in the article")
    bad += [f"quote not in the article: {q[:70]}" for q in [*post["evidence"], post.get("quote", "")]
            if plain(q) not in flat]
    if lost := unsupported(post["text"], source):
        bad.append(f"numbers not in the article: {lost}")
    if clip:
        return bad  # the length of a video is not known here
    post["minutes"] = article.minutes(source)
    if post.get("retelling"):
        bad += retelling(post, source, flat)
        longest = max(longest, LONGEST_RETOLD)
    if post["minutes"] > longest:
        bad.append(f"{post['minutes']} minutes to read, the channel takes up to {longest}")
    return bad


def main(path, drop):
    path = Path(path)
    posts = yaml.safe_load(path.read_text()) or []
    before = copy.deepcopy(posts)
    taken = feed.known_urls(skip=path)
    channel = path.resolve().parent.name
    longest = feed.CHANNELS.get(channel, {}).get("longest", 60)
    with ThreadPoolExecutor(4) as pool:  # article.text keeps what it has read; problems() reports failures
        [pool.submit(article.text, p.get("source") or p["url"]) for p in posts if p.get("url")]
    good = []
    for p in posts:
        bad = problems(p, taken, longest, by_needed=channel == "work")
        print("ok  " if not bad else "FAIL", p.get("title"), *(f"\n       {b}" for b in bad))
        if not bad:
            good.append(p)
            taken.add(p["url"])
    keep = good if drop else posts
    if keep != before:
        path.write_text(yaml.safe_dump(keep, allow_unicode=True, sort_keys=False, width=100))
    return len(good), len(posts)


if __name__ == "__main__":
    ok, total = main(sys.argv[1], "--drop" in sys.argv)
    print(f"{ok} of {total} passed")
    sys.exit(ok == 0 if "--drop" in sys.argv else ok < total)
