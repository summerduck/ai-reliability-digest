import datetime as dt
import json
import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).parents[1] / "feed" / "telegram"))
import article
import check
import retell

import feed

TUESDAY = dt.datetime(2026, 12, 29, 13, 0, tzinfo=dt.UTC)
QUOTE = "a sentence long enough to count as evidence, number one"
SOURCE = f"A Title — Here\n{QUOTE}\n{QUOTE.replace('one', 'two')}\n70,000 rows, 12.46% " + "word " * 400


def post(n=1, **kw):
    return {"url": f"https://example.com/{n}", "title": "A Title – Here",
            "text": "They checked 70,000 rows and got 12.5%. " + "text " * 20,
            "evidence": [QUOTE, QUOTE.replace("one", "two")],
            "cover": {"id": "1-2", "paper": "#a9c3d9"}, **kw}


@pytest.fixture
def channel(tmp_path, monkeypatch):
    monkeypatch.setattr(feed, "D", tmp_path)
    monkeypatch.setattr(feed, "STATE", tmp_path / "state.json")
    monkeypatch.setattr(feed, "CHANNELS", {"work": {
        "chat": -1, "slots": {"weekday": ["12:41", "19:41"], "weekend": []}, "below": 2}})
    (tmp_path / "posts" / "work").mkdir(parents=True)
    (tmp_path / "posts" / "work" / "a.yaml").write_text(yaml.safe_dump([post(1), post(2)]))
    calls = []

    def telegram(method, photo=None, **data):
        calls.append((method, data))
        return [] if method == "getUpdates" else {"message_id": 100 + len(calls)}

    monkeypatch.setattr(feed, "telegram", telegram)
    monkeypatch.setattr(feed, "cover_bytes", lambda p: b"jpg")
    monkeypatch.setattr(feed, "publish", lambda m: calls.append(("publish", m)))
    return calls


def sent(calls):
    return [d for m, d in calls if m == "sendPhoto"]


@pytest.mark.parametrize("time,last,want", [
    ("12:40", "", None),
    ("12:41", "", "2026-12-29 12:41"),
    ("15:00", "2026-12-29 12:41", None),
    ("23:00", "", "2026-12-29 19:41"),  # the missed noon slot is skipped
])
def test_slot_due(channel, time, last, want):
    h, m = map(int, time.split(":"))
    assert feed.slot_due("work", TUESDAY.replace(hour=h, minute=m), last) == want


def test_no_weekend_slots(channel):
    assert feed.slot_due("work", dt.datetime(2027, 1, 2, 22, 0, tzinfo=dt.UTC), "") is None


def test_tick_sends_one_post_per_slot(channel):
    assert not feed.tick(TUESDAY)
    assert not feed.tick(TUESDAY.replace(minute=30))
    assert len(sent(channel)) == 1 and "example.com/1" in sent(channel)[0]["caption"]
    feed.tick(TUESDAY.replace(hour=20))
    assert "example.com/2" in sent(channel)[1]["caption"]


def test_claim_is_published_before_sending(channel):
    feed.tick(TUESDAY)
    kinds = [m for m, _ in channel]
    assert kinds.index("publish") < kinds.index("sendPhoto")


def test_failed_claim_sends_nothing(channel, monkeypatch):
    def refuse(message):
        raise RuntimeError("someone else pushed")
    monkeypatch.setattr(feed, "publish", refuse)
    with pytest.raises(RuntimeError):
        feed.tick(TUESDAY)
    assert not sent(channel)


def test_failed_send_is_tried_again_then_left_for_the_next_slot(channel, monkeypatch):
    ok = feed.telegram

    def down(method, photo=None, **data):
        if method == "sendPhoto":
            raise feed.SendError("down")
        return ok(method, photo, **data)

    monkeypatch.setattr(feed, "telegram", down)
    assert [feed.tick(TUESDAY) for _ in range(4)] == [True, True, True, False]
    monkeypatch.setattr(feed, "telegram", ok)
    feed.tick(TUESDAY.replace(hour=20))
    assert "example.com/1" in sent(channel)[0]["caption"]


def test_empty_queue_is_reported_once(channel):
    for hour, minute in ((13, 0), (20, 0), (20, 30)):
        feed.tick(TUESDAY.replace(hour=hour, minute=minute))
    feed.tick(TUESDAY.replace(day=30))
    feed.tick(TUESDAY.replace(day=30, hour=20))
    assert len([m for m, _ in channel if m == "sendMessage"]) == 1


def test_reactions_are_stored(channel, monkeypatch):
    feed.tick(TUESDAY)
    s = json.loads(feed.STATE.read_text())
    message = s["work"]["sent"][0]["id"]
    monkeypatch.setattr(feed, "telegram", lambda *a, **k: [{"update_id": 5, "message_reaction_count": {
        "chat": {"id": -1}, "message_id": message,
        "reactions": [{"type": {"type": "emoji", "emoji": "👍"}, "total_count": 1}]}}])
    assert feed.read_reactions(s)
    assert s["work"]["sent"][0]["reactions"] == {"👍": 1} and s["updates"] == 6


def test_caption_escapes_html():
    text = feed.caption(post(title="A <b> & B", text="x < y"))
    assert "A &lt;b&gt; &amp; B" in text and "x &lt; y" in text


@pytest.mark.parametrize("change,problem", [
    ({}, None),
    ({"title": "Another title"}, "title"),
    ({"evidence": [QUOTE, "words nobody wrote in that article, not at all"]}, "quote"),
    ({"text": "It came to 31%. " + "text " * 20}, "numbers"),
    ({"text": "Проверили 70 000 строк. " + "текст " * 20}, "the text is in ru"),
    ({"url": "http://example.com/1"}, "https"),
    ({"cover": {}}, "cover"),
])
def test_check(monkeypatch, change, problem):
    monkeypatch.setattr(article, "text", lambda url: SOURCE)
    bad = check.problems(post(**change))
    assert (not bad) if problem is None else any(problem in b for b in bad)


def test_reading_time_skips_references(channel, monkeypatch):
    source = "word " * 1000 + "\n## References\n" + "name " * 1000
    assert article.minutes(source) == 5
    assert article.minutes("word " * 5100) == 25
    assert "About 5 min to read" in feed.caption(post(minutes=5))
    assert "Чытаць каля 5 хв" in feed.caption(post(minutes=5, text="Гадзіннік у Гародні"))
    assert "Читать около 5 мин" in feed.caption(post(minutes=5, text="Часы в Гродно"))
    assert "min to read" not in feed.caption(post())


def test_check_writes_reading_time(channel, monkeypatch, tmp_path):
    monkeypatch.setattr(article, "text", lambda url: SOURCE)
    f = tmp_path / "new.yaml"
    f.write_text(yaml.safe_dump([post(7)]))
    assert check.main(f, drop=False) == (1, 1)
    assert yaml.safe_load(f.read_text())[0]["minutes"] == 2


def test_check_refuses_long_reads(monkeypatch):
    monkeypatch.setattr(article, "text", lambda url: SOURCE + "word " * 7000)
    assert any("minutes" in b for b in check.problems(post(), longest=30))
    assert not check.problems(post(), longest=60)


def test_check_refuses_repeats_and_unreadable(monkeypatch):
    monkeypatch.setattr(article, "text", lambda url: SOURCE)
    assert check.problems(post(), {"https://example.com/1"})
    monkeypatch.setattr(article, "text", lambda url: "a cookie wall")
    assert check.problems(post())


def test_real_queue_is_well_formed():
    urls = []
    for f in (Path(check.__file__).parent / "posts").glob("*/*.yaml"):
        for p in yaml.safe_load(f.read_text()):
            assert check.shape(p) == [], p["title"]
            urls.append(p["url"])
    assert len(urls) == len(set(urls))


def test_quote_is_a_block_and_must_be_in_the_article(monkeypatch):
    assert feed.caption(post(quote="x < y")).endswith("<blockquote>x &lt; y</blockquote>")
    assert "blockquote" not in feed.caption(post())
    monkeypatch.setattr(article, "text", lambda url: SOURCE)
    assert not check.problems(post(quote=QUOTE))
    assert "quote not in the article" in " ".join(check.problems(post(quote="nobody said this")))


def test_two_posts_go_out_together(channel, monkeypatch):
    monkeypatch.setitem(feed.CHANNELS["work"], "posts", 2)
    feed.tick(TUESDAY)
    feed.tick(TUESDAY.replace(minute=30))
    assert ["example.com/1" in sent(channel)[0]["caption"], "example.com/2" in sent(channel)[1]["caption"],
            len(sent(channel))] == [True, True, 2]


def test_only_the_missing_post_of_a_pair_is_sent_again(channel, monkeypatch):
    monkeypatch.setitem(feed.CHANNELS["work"], "posts", 2)
    ok = feed.telegram

    def second_fails(method, photo=None, **data):
        if method == "sendPhoto" and "example.com/2" in data["caption"]:
            raise feed.SendError("down")
        return ok(method, photo, **data)

    monkeypatch.setattr(feed, "telegram", second_fails)
    assert feed.tick(TUESDAY)
    monkeypatch.setattr(feed, "telegram", ok)
    for _ in range(3):
        assert not feed.tick(TUESDAY.replace(hour=14))
    assert len(sent(channel)) == 2 and "example.com/2" in sent(channel)[1]["caption"]


OPEN = SOURCE + " License URL: https://creativecommons.org/licenses/by/4.0/ "


def retold(**kw):
    parts = ["They checked 70,000 rows. " + "word " * 400, {"h": "A heading"}, {"q": QUOTE},
             {"list": ["one", "two"]}, {"img": "a-g001.jpg", "caption": "A dog", "crop": [0, 0, 1, 0.5]}]
    return post(url="https://pmc.ncbi.nlm.nih.gov/articles/PMC123", retelling=parts, **kw)


def test_retelling_is_checked_like_the_post(monkeypatch):
    fetched = []
    monkeypatch.setattr(retell, "fetch", fetched.append)
    monkeypatch.setattr(article, "text", lambda url: OPEN)
    p = retold()
    assert not check.problems(p) and fetched == [p]
    bad = retold()
    bad["retelling"] += ["It was 99.9% and “nobody said this at all”."]
    report = " ".join(check.problems(bad))
    assert "numbers" in report and "quote not in the article" in report
    monkeypatch.setattr(article, "text", lambda url: SOURCE)
    assert "no open licence" in " ".join(check.problems(retold()))
    assert len(fetched) == 1


@pytest.mark.parametrize("name,ok", [
    ("licenses/by/4.0", True), ("licenses/by-nc/4.0", True), ("publicdomain/zero/1.0", True),
    ("licenses/by-nd/4.0", False), ("licenses/by-nc-nd/4.0", False)])
def test_licences_that_allow_pictures(name, ok):
    assert bool(retell.licence(f"License URL: https://creativecommons.org/{name}/")) == ok


def test_retelling_page_and_link(channel, monkeypatch):
    made = {}

    def telegraph(method, **data):
        made.update(data)
        return {"access_token": "t", "url": "https://telegra.ph/x"}

    monkeypatch.setattr(retell, "telegraph", telegraph)
    monkeypatch.setattr(article, "text", lambda url: OPEN)
    (feed.D / "posts" / "work" / "a.yaml").write_text(yaml.safe_dump([retold()]))
    feed.tick(TUESDAY)
    assert "telegra.ph/x" in sent(channel)[0]["caption"] and "about 2 min" in sent(channel)[0]["caption"]
    assert "pictures/PMC123/a-g001-0-0-100-50.jpg" in made["content"] and "CC BY 4.0" in made["content"]


def test_post_goes_out_when_the_page_cannot_be_made(channel, monkeypatch):
    def down(*a, **k):
        raise ValueError("down")
    monkeypatch.setattr(retell, "telegraph", down)
    monkeypatch.setattr(article, "text", lambda url: OPEN)
    (feed.D / "posts" / "work" / "a.yaml").write_text(yaml.safe_dump([retold()]))
    assert not feed.tick(TUESDAY)
    assert "telegra.ph" not in sent(channel)[0]["caption"]


def test_work_posts_say_who_published_them(monkeypatch):
    monkeypatch.setattr(article, "text", lambda url: SOURCE)
    assert "no `by`" in " ".join(check.problems(post(), by_needed=True))
    p = post(by="R&D at Example")
    assert not check.problems(p, by_needed=True)
    assert "</b>\nR&amp;D at Example\nAbout" in feed.caption(p)


def test_video_stands_on_the_paper_in_its_description(monkeypatch):
    links = ["https://sponsor.com", "https://arxiv.org/abs/2612.00001"]
    monkeypatch.setattr(article, "videos", lambda: {"abcdefghijk": ("Loud Title", links)})
    monkeypatch.setattr(article, "text", lambda url: SOURCE)
    p = post(url="https://www.youtube.com/watch?v=abcdefghijk", title="Loud Title", by="Two Minute Papers",
             source="https://huggingface.co/papers/2612.00001")
    assert not check.problems(p, by_needed=True)
    assert "\nTwo Minute Papers\nVideo\n" in feed.caption(p)
    assert "description" in " ".join(check.problems({**p, "source": "https://other.com/x"}))
    assert "video's title" in " ".join(check.problems({**p, "title": "Other"}))
    assert "not among" in " ".join(check.problems({**p, "url": "https://youtu.be/kkkkkkkkkkk"}))
