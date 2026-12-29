# Telegram feed

Two channels with a few articles a day, each with a short summary in the language of the article and an old engraving as the cover.

| | work | life |
|---|---|---|
| About | building on ready AI models, software engineering | history, books, music, dogs, coffee, perception |
| Posts, London time | weekdays 12:41 and 19:41 | weekdays 21:11, weekends 11:11 and 21:11 |

- `Feed collect` (Saturday, retry on Sunday): Claude finds, reads and writes the posts by the rules in `collect.md`.
  `check.py` then opens every article again and drops posts whose title, quotes or numbers are not in it.
- `Feed send` (every 15 minutes): `feed.py tick` posts the next one from `posts/<channel>/` when a slot
  in `channels.yaml` has come, and stores reactions. A missed slot is skipped, its post waits for the next one.
- `state.json` holds what was sent. A post is claimed there and pushed before sending, so it cannot go out twice.

Secrets (Settings → Secrets → Actions): `TELEGRAM_BOT_TOKEN` from @BotFather, `CLAUDE_CODE_OAUTH_TOKEN`
from `claude setup-token` (uses the Claude subscription, lasts a year). Without them the jobs only warn.

To change the schedule edit `channels.yaml`; to change what is picked edit `collect.md`; to drop a post
delete it from its file. By hand: `python3 feed/telegram/feed.py --help`, `feed/telegram/collect.sh work 3`.

Numbers and quotes are checked by code. Whether the text states them correctly is not.

Engravings: [Old Book Illustrations](https://www.oldbookillustrations.com) through the dataset
gigant/oldbookillustrations, CC BY-NC 4.0. They are not stored here.
