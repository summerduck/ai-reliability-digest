# Finite feed: requirements

**Job:** in a bored minute, give me something interesting within a second, and stop before I get tired.

| Finding | Requirement |
|---|---|
| Trigger is any idle minute, not a set time | Opens straight on card 1: no login, menu or topic picker |
| Endless scrolling ends in fatigue | Exactly 10 cards, then a real end. No "load more" |
| Limits alone don't hold | Replace the habit; no blocking or guilt |
| Nothing sticks afterwards | One optional "thought to keep" at the end |
| Interest is in how things work inside | Every card explains a mechanism or tests an idea |
| Mixed card types, two languages | Stories, sound demos, interactive drawings; Russian and English |

**Topics:** specialty coffee processes and physics, music theory and production, hardware (single-purpose, retro, e-ink), AI, books and notes, hypotheses.

**Never show:** war, other people's success stories, productivity advice.

**Out of scope:** friends' stories, comments, followers, streaks, notifications, accounts.

**Every card** links its source and states its caveat.

## Test: 7 days

- Finished feeds ending in "fresh" or "same" rather than "tired": at least 70%.
- Opened instead of a social app on at least 4 of 7 days.
- At least 4 of 10 cards marked "more like this"; topics below that get replaced.

Thresholds are starting guesses, not benchmarks. Stop if it isn't opened on 4 days.

The prototype holds one hand-made deck, so it tests format and topics, not return visits.
Those need a fresh deck every day.

## Deck 2 changes

- Seven longer stories instead of ten cards; about two thirds on testing and AI, drawn from `feeds.yaml`.
- The opening is always visible and the full retelling opens in place. Opening a story is the interest signal.
- Retell from the full article, never from search snippets. State the source's weak points. Label anything added.
- Writing: plain descriptive headlines, connected prose, no hooks, slogans or tidy closing lines.
- `deck-1.html` keeps the first version.

## Design 2 changes

- Every story opens with one large chart or diagram on its own colour field; it carries the story, not decoration.
- At least one more figure inside. Use the source's own figures when the licence allows, unmodified and credited.
- Say on the chart when values were read off a figure or calculated. Never plot invented data.
- `img/` holds figures from Méndez Harper, Bumbaugh and Hendon, iScience 2024 (doi 10.1016/j.isci.2024.110639), CC BY-NC-ND 4.0, unmodified.

## Deck 3 changes

- Each piece starts with something to play with (game, simulator, drawing, sound); the explanation comes after.
- Before the game: two or three sentences on what this is about, then one line on what to do. No unexplained terms.
- Pieces are clearly separate: numbered, own colour, listed at the top, with a "next topic" line between them.
- Each piece ends with a check that takes about a minute, works on a phone inside the page and gives an answer at once. No computer or equipment, nothing to save for later, no task list.
- Statistics pieces are original implementations inspired by Seeing Theory, linked to the matching chapter; no code or visuals copied.

## Deck 4: reading first

Feedback on deck 3: the context works, but no topic list at the top, not everything should be a game, and there should be papers.

What people who study interactive reading recommend, and how it is used here:

| Source | Idea | In deck 4 |
|---|---|---|
| Bret Victor, [Explorable Explanations](https://worrydream.com/ExplorableExplanations/) | numbers in the prose react to the reader | draggable numbers inside sentences |
| Hohman, Conlen, Heer, Chau, [Communicating with Interactive Articles](https://distill.pub/2020/communicating-with-interactive-articles/) | prediction before data, details on demand; interactivity can also distract | one optional forecast, original quotes behind a tap |
| Archie Tse and Gregor Aisch, New York Times graphics ([Aisch's post](https://vis4.net/blog/in-defense-of-interactive-graphics)) | readers scroll; never hide the important part behind a click | the brewer cutaway follows the scroll, the forecast chart reveals itself |
| Nicky Case, Andy Matuschak | sandboxes, questions embedded in text | considered, not used: too close to games |

Rules:

- An article must make full sense with nothing tapped.
- At most two or three interactive spots per article, each inside the sentence or figure it explains.
- Built on a primary paper that was actually read. Byline, year and link under the title.
- Quotes are checked against the paper's text when the page is built. Values read off a figure are labelled as such.
- Reuse original figures only under CC BY or CC0, with credit. Otherwise redraw.
- No tasks at the end.
- If an article is about a physical object, draw a cutaway.

Figure credits: `img/brew-fig4a.jpg` and `img/brew-fig4c.jpg` from Batali et al. 2020 (CC BY 4.0, cropped), `img/groove-fig1a.jpg` from Witek et al. 2014 (CC BY, cropped).

### Format: covers and pages

Feedback: one long feed makes skipping an article slow; turning pages like in a book appeals, so does choosing by cover. Issues should hold about ten articles, as first agreed.

- The issue opens on covers, one at a time or all at once. A cover opens one article.
- An article reads as book pages (swipe, tap near an edge, arrows, keys) or as one scroll. All four combinations use the same articles, so they can be compared. The choice is remembered.
- Turning past the last page moves to the next cover. After the tenth cover the issue ends.
- An unfinished article reopens where it was left.
- Mix: four long reads (3 to 4 min) and six short ones (1 to 2 min).

More figure credits: `img/dog-fig1a.jpg`, `img/dog-fig1b.jpg` from Hart et al. 2013 (CC BY 2.0, cropped).

## Voice: the original, shortened

- An article is an abridgement of the paper, not a popular-science retelling: the authors' order, terms, tone and "we".
- Openly licensed papers (CC BY, CC0): the text is made of the authors' own sentences with cuts marked by "…". Russian pieces are a translation of exactly those sentences, with a switch to the English original.
- Papers without a confirmed open licence: a retelling with short quotations, labelled as such.
- Editor's comments (caveats, updates, term definitions) sit in a separate block labelled "Комментарий" / "Note", never mixed into the authors' text.
- The build fails if an English quotation is not found verbatim in the source text. Translations are not covered by this check and need reading.
- Titles are the papers' own titles, in the original language, checked against the source. No invented headlines, no teaser endings in the standfirst.

## Rules added after the expert review of issue 4

- Read the sentence before and after every cut (`build.py --cuts`). A cut must not remove a condition, a hedge or a limitation.
- A caveat stands right beside the claim it limits. The last word in an article belongs to its authors.
- Headings are the paper's own or absent. The byline names the licence and says the text is abridged.
- A chart shows uncertainty and unresolved cases, not only the point estimate.
- The page needs no network after loading: fonts are embedded.
- Reading resumes at the paragraph, survives rotation and reload, and any article can end the session ("На сегодня хватит").
- "Read" means the end was reached after at least a third of the normal reading time.
- The generator lives in `feed/build/`: `fetch.py`, then `build.py`.

## Telegram version (trial)

One post per article: an old engraving on coloured paper as the cover, linked original title, then two or three sentences with the main caveat. Posted silently by `feed/telegram/send.py`. The bot token is never committed.

### Work channel (from 29 December 2026)

- For a reader moving towards Applied AI Engineer: building on top of ready models, not training them.
- Two posts each weekday, about 12:41 and 19:41 London time. Fewer if there are not enough good articles.
- Per ten posts, roughly: 4 on building (agents, RAG, context, tools), 2 on evals and quality, 2 on software engineering (architecture, reliability, incidents), 2 on company cases. No test automation.
- Take pieces with data, an experiment, code or a real incident, from about the last two months; older ones only if they stand out. No announcements, product promotion, tips lists or funding news.
- Read the whole article before writing. Every number comes from it, and the main caveat is stated. Upvotes are not a selection criterion.
- One file a week, `feed/telegram/week-<first day>.txt`; `send.py <file> --slot` posts the one due. General interests get a separate channel later.
