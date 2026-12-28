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
