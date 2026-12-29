# Telegram feed

Two channels with a few articles a day, each with a short summary in the language of the article and an old engraving as the cover.

| | work | life |
|---|---|---|
| About | building on ready AI models, software engineering | history, books, music, dogs, coffee, perception |
| Posts, London time | two on weekdays by 8:00 | two every day by 8:00 |

- `Feed collect` (Saturday, retry on Sunday): Claude finds, reads and writes the posts by the rules in `collect.md`.
  `check.py` then opens every article again and drops posts whose title, quotes or numbers are not in it.
- `Feed send` (every 15 minutes in the morning): `feed.py tick` posts the next ones from `posts/<channel>/` when a slot
  in `channels.yaml` has come, and stores reactions. A missed slot is skipped, its post waits for the next one.
- Some long papers get a retelling with pictures (`retelling` in the post, `retell.py`). It is published on
  telegra.ph when the post goes out. Pictures are copied to `pictures/<PMC number>/`, only from papers with
  a CC BY, BY-SA, BY-NC or CC0 licence.
- `state.json` holds what was sent. A post is claimed there and pushed before sending, so it cannot go out twice.

Secrets (Settings → Secrets → Actions): `TELEGRAM_BOT_TOKEN` from @BotFather, `CLAUDE_CODE_OAUTH_TOKEN`
from `claude setup-token` (uses the Claude subscription, lasts a year). Without them the jobs only warn.

To change the schedule edit `channels.yaml`; to change what is picked edit `collect.md`; to drop a post
delete it from its file. By hand: `python3 feed/telegram/feed.py --help`, `feed/telegram/collect.sh work 3`.

Numbers and quotes are checked by code. Whether the text states them correctly is not.

Engravings: [Old Book Illustrations](https://www.oldbookillustrations.com) through the dataset
gigant/oldbookillustrations, CC BY-NC 4.0. They are not stored here.
