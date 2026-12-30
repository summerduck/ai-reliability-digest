"""Sends the channels' posts: channels.yaml says when and how many at a time.

  python3 feed.py tick         read reactions, then send whatever is due (safe to run any time)
  python3 feed.py send life    send the channel's next post now, outside the schedule
  python3 feed.py need work    "yes" when the queue is short enough to collect new posts
  python3 feed.py say work "text"   a plain message, used for failures
  add --dry to print instead of sending

Needs TELEGRAM_BOT_TOKEN. The state is state.json in git: a post is claimed there and pushed
before it is sent, so two machines cannot send the same one.
"""
import datetime as dt
import html
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import article
import requests
import retell
import yaml

D = Path(__file__).parent
STATE = D / "state.json"
TRIES = 3
CHANNELS = yaml.safe_load((D / "channels.yaml").read_text())


class SendError(Exception):
    pass


def load():
    s = json.loads(STATE.read_text()) if STATE.exists() else {}
    s.setdefault("updates", 0)
    for name in CHANNELS:
        s.setdefault(name, {"slot": "", "tries": 0, "warned": False, "sent": []})
    return s


def save(s):
    STATE.write_text(json.dumps(s, ensure_ascii=False, indent=1) + "\n")


def queue(name, s):
    sent = {p["url"] for p in s[name]["sent"]}
    posts = [p for f in sorted((D / "posts" / name).glob("*.yaml"))
             for p in yaml.safe_load(f.read_text()) or []]
    return [p for p in posts if p["url"] not in sent]


def known_urls(skip=None):
    s = load()
    urls = {p["url"] for name in CHANNELS for p in s[name]["sent"]}
    for f in (D / "posts").glob("*/*.yaml"):
        if skip is None or f.resolve() != Path(skip).resolve():
            urls |= {p["url"] for p in yaml.safe_load(f.read_text()) or []}
    return urls


def slot_due(name, now, last):
    """The latest slot already reached today, if nothing went out for it yet. Missed ones are
    skipped, so a late start sends one post and not a pile."""
    slots = CHANNELS[name]["slots"]["weekend" if now.weekday() >= 5 else "weekday"]
    reached = [f"{now:%Y-%m-%d} {t}" for t in slots if t <= f"{now:%H:%M}"]
    return reached[-1] if reached and reached[-1] > last else None


SHORT = {"en": "Short version with pictures, about {} min", "be": "Коратка і з малюнкамі, каля {} хв",
         "ru": "Коротко и с картинками, около {} мин"}
VIDEO = {"en": "Video", "be": "Відэа", "ru": "Видео"}
READ = {"en": "About {} min to read", "be": "Чытаць каля {} хв", "ru": "Читать около {} мин"}


def language(s):
    """Of the languages the channels use: Belarusian has letters that Russian does not."""
    if re.search("[ўі]", s.lower()):
        return "be"
    return "ru" if len(re.findall("[а-яё]", s.lower())) > len(re.findall("[a-z]", s.lower())) else "en"


def caption(p, page=None):
    e = html.escape
    about = [e(p["by"])] if p.get("by") else []
    if article.VIDEO.match(p["url"]):
        about.append(VIDEO[language(p["text"])])
    elif p.get("minutes"):
        about.append(READ[language(p["text"])].format(p["minutes"]))
    about = "".join("\n" + line for line in about)
    quote = f'\n\n<blockquote>{e(p["quote"].strip())}</blockquote>' if p.get("quote") else ""
    short = ""
    if page:
        short = SHORT[language(p["text"])].format(max(1, round(retell.length(p) / article.WORDS_A_MINUTE)))
        short = f'\n\n<a href="{e(page)}">{short}</a>'
    return (f'<b><a href="{e(p["url"])}">{e(p["title"])}</a></b>{about}\n\n{e(p["text"].strip())}'
            f'{quote}{short}')


def telegram(method, photo=None, **data):
    # Errors never carry the address: it contains the token.
    url = f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/{method}"
    try:
        r = requests.post(url, data=data, files={"photo": photo} if photo else None, timeout=60)
        answer = r.json()
    except (requests.RequestException, ValueError) as e:
        raise SendError(f"{method}: {type(e).__name__}") from None
    if not answer.get("ok"):
        raise SendError(f"{method}: {answer.get('error_code')} {answer.get('description')}")
    return answer["result"]


def git(*args):
    return subprocess.run(["git", *args], cwd=D, check=True, capture_output=True, text=True).stdout


def publish(message):
    """Commit the state and push it to main. Raises when another machine got there first."""
    git("commit", "-m", message, "--", "state.json")
    for last in (False, True):
        try:
            git("push", "origin", "HEAD:main")
            return
        except subprocess.CalledProcessError:
            if last:
                raise
            git("fetch", "origin", "main")
            try:
                git("rebase", "FETCH_HEAD")
            except subprocess.CalledProcessError:
                git("rebase", "--abort")
                raise


def cover_bytes(p):
    """A missing picture is no reason to lose a post."""
    try:
        import covers
        return covers.make(p["cover"])
    except Exception as e:  # noqa: BLE001
        print("no cover:", type(e).__name__, e)
        return None


def retelling_page(name, p):
    """Without the page the post still goes out, only without the short version."""
    if not p.get("retelling"):
        return None
    try:
        rights = retell.licence(article.text(p.get("source") or p["url"]))
        return retell.publish(p, language(p["text"]), rights, CHANNELS[name].get("name", "feed"))
    except Exception as e:  # noqa: BLE001
        print("no retelling:", type(e).__name__, e)
        return None


def deliver(name, p):
    text = caption(p, retelling_page(name, p))
    common = {"chat_id": CHANNELS[name]["chat"], "parse_mode": "HTML", "disable_notification": "true"}
    photo = cover_bytes(p)
    if photo:
        m = telegram("sendPhoto", photo, caption=text, **common)
    else:
        m = telegram("sendMessage", text=text, **common)
    return m["message_id"]


def send_next(name, s, slot, last=True):
    """The slot counts as done only with its last post, so a break in between loses nothing."""
    c, waiting = s[name], queue(name, s)
    if not waiting:
        if not c["warned"]:
            c.update(slot=slot, warned=True)
            save(s)
            publish(f"feed: {name} queue is empty")
            telegram("sendMessage", chat_id=CHANNELS[name]["chat"], disable_notification="true",
                     text="Посты закончились: новый сбор не прошёл или ещё не запускался.")
        return None
    p, before = waiting[0], c["slot"]
    record = {"url": p["url"], "title": p["title"], "id": None, "slot": slot}
    c["sent"].append(record)
    c.update(slot=slot if last else before, warned=False)
    save(s)
    publish(f"feed: claim {name} {slot}")
    try:
        record["id"] = deliver(name, p)
    except SendError:
        c["sent"].remove(record)
        c["tries"] += 1
        if c["tries"] < TRIES:
            c["slot"] = before  # the next tick tries again
        else:
            c.update(tries=0, slot=slot)  # give up on this slot, keep the post for the next one
        save(s)
        publish(f"feed: {name} {slot} was not sent")
        raise
    c["tries"] = 0
    save(s)
    publish(f"feed: sent {name} {slot}")
    print("sent", name, record["id"], p["title"])
    return record["id"]


def read_reactions(s):
    """Telegram keeps reaction updates for a day, so every tick stores the new ones."""
    updates = telegram("getUpdates", offset=s["updates"], timeout=0,
                       allowed_updates=json.dumps(["message_reaction_count"]))
    by_chat = {c["chat"]: name for name, c in CHANNELS.items()}
    changed = False
    for u in updates:
        s["updates"] = u["update_id"] + 1
        r = u.get("message_reaction_count")
        name = r and by_chat.get(r["chat"]["id"])
        for p in s[name]["sent"] if name else ():
            if p["id"] == r["message_id"]:
                p["reactions"] = {x["type"].get("emoji", "custom"): x["total_count"]
                                  for x in r["reactions"]}
                changed = True
    return changed


def tick(now, dry=False):
    s, failed = load(), False
    if not dry:
        try:
            if read_reactions(s):
                save(s)
                publish("feed: reactions")
        except SendError as e:
            print("reactions:", e)
    for name in CHANNELS:
        slot = slot_due(name, now, s[name]["slot"])
        left = CHANNELS[name].get("posts", 1) - sum(p.get("slot") == slot for p in s[name]["sent"])
        if not slot:
            print(name, "nothing due,", len(queue(name, s)), "waiting")
        elif dry:
            print(name, slot, "->", *(p["title"] for p in queue(name, s)[:left]))
        else:
            try:
                for n in range(left, 0, -1):
                    if send_next(name, s, slot, last=n == 1) is None:
                        break
            except SendError as e:
                failed = True
                print(name, "failed:", e)
    return failed


def main(what, *args, dry=False):
    now = dt.datetime.now(ZoneInfo("Europe/London"))
    if what == "tick":
        return tick(now, dry)
    if what == "send":
        s = load()
        if dry:
            print(caption(queue(args[0], s)[0]))
        else:
            # keep the day's slots open: this post is an extra
            send_next(args[0], s, s[args[0]]["slot"])
    elif what == "need":
        c = CHANNELS[args[0]]
        print("yes" if len(queue(args[0], load())) < c["below"] else "no")
    elif what == "say":
        telegram("sendMessage", chat_id=CHANNELS[args[0]]["chat"], text=args[1],
                 disable_notification="true")
    else:
        print(__doc__)
    return False


if __name__ == "__main__":
    words = [a for a in sys.argv[1:] if a != "--dry"] or ["help"]
    sys.exit(main(*words, dry="--dry" in sys.argv))
