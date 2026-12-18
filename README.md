# open-sports-data/indycar

IndyCar Series calendars, sessions and winners, 1996 → present, in
the same JSON schema as the sibling open-sports-data motor repos
(motogp, formula1, …). Compiled for the Momentum / SportCal
calendar pipeline (`gen_indycar_opensports.py` +
`build_indycar_history_feeds.py` in sportcal-sync).

## Licence

CC0 1.0 (see `LICENSE`). The underlying facts come from Wikipedia
(CC BY-SA 4.0) season articles and from the official indycar.com
Weekend Schedule PDFs; this dataset is an original compilation of
those facts (dates, times, venues, winners) and is released into
the public domain. Per-source citations: `SOURCES.md`.

## Layout

- `json/<season>.json` — one file per season:
  `{competition, season, license, rounds: [{round, grand_prix,
  circuit, location, country, official_name, sessions:
  [{session, display, date, time}], result: {winner, team}}]}`.
  All `date`/`time` values are **UTC**; `time` is `null` when the
  start time is not (yet) published — the round then ships as a
  TBD all-day event downstream, never with an invented time.
- `results/<season>.json` — the winner/team per round, extracted
  from the same season files.
- `tools/build_dataset.py` — the reproducible builder (Wikipedia
  history parser + indycar.com Weekend Schedule PDF compiler).
  `tools/_history_parser.py` and `tools/_pdf_parser.py` are its
  parsing modules.

## Coverage

- **History 1996 → 2025** (453 races): race-level (date, venue,
  winner, team) from the English Wikipedia season articles. ONE
  competition across the lineage: the 1996 and 1996–97 Indy Racing
  League seasons, Indy Racing League 1998–2002, IndyCar Series
  2003 →. CART (1979–2007) is a **separate series and is not
  included**. Cancelled/abandoned races (no winner) are excluded
  and listed in `SOURCES.md`.
- **2026** (18 rounds, 90 sessions): full session compilation from
  the official Weekend Schedule PDFs — practice, qualifying, warm
  up, final/high-line practice on ovals, and the bespoke two-week
  Indianapolis 500 programme. Race time = the green-flag time.
- **2027** (18 rounds): race-level, times `null` — no Weekend
  Schedule PDFs were posted yet at build time (checked
  2026-12-18); each round upgrades to full sessions when its PDF
  lands.

## Session kinds

Regular rounds: `P1` `P2` `P3` (practice, where listed), `Q`
(qualifying), `WUP` (warm up, where listed), `FP` (final practice,
ovals), `HLP` (high-line practice, ovals), `RACE`.
Indianapolis 500 only: `P1`..`P7`, `Q1` (Saturday qualifying),
`Q2` (Sunday qualifying), `CARB` (Carb Day final practice),
`RACE`.

## Rebuild

```
python3 tools/build_dataset.py            # fetches sources itself
python3 tools/build_dataset.py --wiki-dir DIR --pdf-dir DIR
```
