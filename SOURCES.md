# Sources — open-sports-data/indycar

Compiled 2026-12-18. Qualifying monetizable sources only
(Wikipedia CC BY-SA 4.0; own CC0 compilation of official facts).

## Calendars, venues, winners (all seasons)

English Wikipedia season articles, one per season, via the MediaWiki
API (`action=parse`, wikitext): "1996 Indy Racing League",
"1996–97 Indy Racing League", "1998 Indy Racing League" …
"2002 Indy Racing League", "2003 IndyCar Series" … "2027 IndyCar
Series". Schedule table (round, date, race name, track, location)
+ Results table (winner, team). The parser aligns the two tables
per race; every results row of every season was consumed (the only
winner-less events are the cancelled races below).

Double-headers: two races sharing a name/track on nearby dates are
suffixed " - Race 1" / " - Race 2" (e.g. Texas 2011, Toronto 2014,
Milwaukee 2027, where the second row's name cell holds only its
start time and the name is rowspan'd from the first row).

### Excluded — cancelled / abandoned races (no winner exists)

- Charlotte 1999 — VisionAire 500K (cancelled)
- Detroit 2009 — Detroit Indy Grand Prix (cancelled, economic)
- Las Vegas 2011 — IZOD IndyCar World Championship (abandoned)
- Qingdao 2012 — Indy Qingdao 600 (cancelled)
- Brasília 2015 — Itaipava Brasilia Indy 300 (cancelled)
- Toronto 2021 — Honda Indy Toronto (cancelled, COVID-19)

## CART (1979–2003) + Champ Car World Series (2004–2007)

Added 2026-12-18 (Marc's decision: the full rival lineage, kept
differentiated from the IRL/IndyCar line until the 2008
reunification). English Wikipedia season articles, one per season,
via the MediaWiki API (`action=parse`, wikitext): "1979
SCCA/CART Indy Car Series", "1980 CART PPG Indy Car World Series"
… "1995 CART PPG Indy Car World Series" (the 1992–1995 titles
redirect to the same articles without "CART"), "1996 PPG Indy Car
World Series", "1997 CART PPG World Series", "1998–2002 CART
FedEx Championship Series", "2003 Champ Car World Series"
(sanctioned by CART; compiled as CART), "2004–2007 Champ Car
World Series". Schedule table (round, date, race name, circuit,
location) + Results table (winning driver, winning team), parsed
by `tools/_cart_parser.py` (grid expansion with rowspan — twin
races share a schedule row — and name-based alignment: the two
tables number their rounds differently whenever a race is
cancelled mid-sequence, e.g. Texas 2001). Validated per season
against the championship race counts: 456 races in total
(CART 401, Champ Car 55), every race with winner and team.

### Excluded — not championship races held under CART/Champ Car

Schedule rows the articles themselves label "C" (cancelled) or
"NC" (non-championship) are excluded:

- Cancelled: Kraco Car Stereo 150, Phoenix 1983 (rain); Rio 200,
  2001; Firestone Firehawk 600, Texas 2001 (cancelled on race
  day, driver-safety); German 500, Lausitz 2002 (venue
  insolvency); King Taco 500, Fontana 2003 (California
  wildfires); Champ Car China Grand Prix (Zhuhai), Grand Prix of
  Denver and Grand Prix Arizona, all 2007 (cancelled before the
  season). The 1999 Hawaiian Super Prix appears only as a
  cancelled row of that season's results table (a planned
  non-championship exhibition, never held; never in the
  schedule).
- Non-championship ("NC"): the Marlboro Challenge exhibitions
  (1987–1992) and the 1981 and 1982 Indianapolis 500s — those
  two 500s were USAC Gold Crown rounds, not CART championship
  rounds, as the season articles' own "NC" label states. (The
  1979, 1980 and 1983–1995 Indianapolis 500s WERE CART rounds
  and are included.)

### Race start times — exact vs approximate

Marc's rule (2026-12-18, the MotoGP 2002–2022 precedent): a race
is always a timed event, because the timed event carries the
race and championship details. No qualifying source publishes
per-race start times for this era, so:

- **Exact (15 races)**: the Indianapolis 500, 1979–1995 —
  11:00 AM local. The documented pre-2005 scheduled start
  (engines 10:52 AM EST, green flag 11:00 AM EST, as stated in
  the "Indianapolis 500" article); Indianapolis did not observe
  daylight saving, so 11:00 local = 16:00 UTC.
- **Approximate (441 races)**: the era's standard local slot for
  the race's weekday — CART: Sunday 13:00, Saturday 14:00, other
  days 13:00; Champ Car: Sunday 14:00, Saturday 14:00, other
  days 14:00 — converted to UTC with the circuit municipality's
  IANA zone and stored with `approx: true`, which the calendar
  pipeline renders as an approximate time, never as an exact one.
  One documented exception inside the approximate set: Houston
  2006, a Saturday-night race under lights, takes 20:00 local.
  The full basis log is kept with the build
  (sportcal-sync, `indycar-cart-build/APPROX.md`).

No practice or qualifying sessions are compiled for this era: no
qualifying source documents complete session programmes for
these seasons (the same reason the IRL history is race-only).

## Session times — 2026 (official indycar.com Weekend Schedule PDFs)

URL pattern (verified live 2026-12-18):
`https://www.indycar.com/-/media/Files/2026/NICS/<NN-CODE>/indycar-weekendschedule-[v<N>-]<CODE>26.pdf`
— the highest published revision of each PDF was used. Each PDF
states its own timezone ("All times local"); times were converted
to UTC with that zone. The RACE time is the green-flag time printed
beside the lap count when present, else the race block's start
time. A non-existent URL redirects to a page-not-found HTML page —
existence was verified by content, not status code.

| Rd | Event | PDF |
|----|-------|-----|
| 1 | St. Petersburg | https://www.indycar.com/-/media/Files/2026/NICS/01-STP/indycar-weekendschedule-STP26.pdf |
| 2 | Phoenix | https://www.indycar.com/-/media/Files/2026/NICS/02-PHX/indycar-weekendschedule-PHX26.pdf |
| 3 | Arlington | https://www.indycar.com/-/media/Files/2026/NICS/03-ARL/indycar-weekendschedule-v2-ARL26.pdf |
| 4 | Barber | https://www.indycar.com/-/media/Files/2026/NICS/04-ALA/indycar-weekendschedule-v2-ALA26.pdf |
| 5 | Long Beach | https://www.indycar.com/-/media/Files/2026/NICS/05-LB/indycar-weekendschedule-v2-LB26.pdf |
| 6 | Sonsio GP (IMS road) | https://www.indycar.com/-/media/Files/2026/NICS/06-IMSRC/indycar-weekendschedule-v2-IMSRC26.pdf |
| 7 | Indianapolis 500 | https://www.indycar.com/-/media/Files/2026/NICS/07-500/indycar-weekendschedule-v4-26I500.pdf |
| 8 | Detroit | https://www.indycar.com/-/media/Files/2026/NICS/08-DET/indycar-weekendschedule-DET26.pdf |
| 9 | WWTR | https://www.indycar.com/-/media/Files/2026/NICS/09-STL/indycar-weekendschedule-v2-STL26.pdf |
| 10 | Road America | https://www.indycar.com/-/media/Files/2026/NICS/10-RA/indycar-weekendschedule-v2-RA26.pdf |
| 11 | Mid-Ohio | https://www.indycar.com/-/media/Files/2026/NICS/11-MID/indycar-weekendschedule-v2-MID26.pdf |
| 12 | Nashville | https://www.indycar.com/-/media/Files/2026/NICS/12-NSH/indycar-weekendschedule-v4-NSH26.pdf |
| 13 | Portland | https://www.indycar.com/-/media/Files/2026/NICS/13-POR/indycar-weekendschedule-POR26.pdf |
| 14 | Markham | https://www.indycar.com/-/media/Files/2026/NICS/14-MRKM/indycar-weekendschedule-v3-MRKM26.pdf |
| 15 | Washington | https://www.indycar.com/-/media/Files/2026/NICS/15-WASH/indycar-weekendschedule-v2-WASH26.pdf |
| 16+17 | Milwaukee DH | https://www.indycar.com/-/media/Files/2026/NICS/16-17-MIL/indycar-weekendschedule-v5-MIL26.pdf |
| 18 | Laguna Seca | https://www.indycar.com/-/media/Files/2026/NICS/18-LAG/indycar-weekendschedule-v5-LAG26.pdf |

### 2026 compilation notes (anomalies, all PDF-sourced)

- **Indianapolis 500 (bespoke)**: PDF sessions are "PRACTICE 1..8"
  + qualifying blocks across two weeks. Mapping: Practices 1–7 →
  P1..P7; Practice 8 (Miller Lite Carb Day final practice) → CARB.
  Weather reshaped the weekend: Practice 5 (Sat May 16) was
  **cancelled** — kept as a date-only session (time null). Day-1
  qualifying moved to Sunday: "ALL CARS (ONE ATTEMPT ONLY)" (Sun
  12:00 ET) → Q1; "TOP 12 QUALIFYING" (Sun 16:30 ET, with the
  Firestone Fast 6 immediately after) → Q2. Race green flag Sun
  May 24 12:45 ET.
- **Nashville (R12)**: the race was rain-postponed to **Monday
  Jul 20** (green flag 15:05 CT) — the final PDF (v4) is titled
  for the Monday programme and is the source of record.
- **Milwaukee DH (R16/17)**: one PDF covers both races. Friday
  practice + Saturday qualifying (10:00 CT, sets both grids —
  assigned to R16) + Saturday Race 1 (13:30 CT, broadcast time; no
  separate green-flag time printed) → R16; Sunday Race 2 (green
  flag 12:20 CT) → R17. The final PDF revision contains **no
  Sunday warmup** (press previews mentioned one) — not compiled.
  Race 1 was halted by weather and resumed Sunday 17:00 CT after
  Race 2; the resumption block is a continuation of the same race,
  not a separate session, and is not compiled as one.
- **Sonsio GP (R6)**: the final PDF carries a Saturday 11:30 ET
  block whose session-name text did not survive the PDF text
  layer; the official IndyCar Fast Facts for the event list the
  Saturday 11:30 session as the Warmup — compiled as WUP 11:30 ET
  (the session was later cancelled for weather; compiled as
  scheduled, per the Weekend Schedule PDF).
- **Washington (R15)**: the PDF's Sunday "PRE-RACE SHOW" block is
  a broadcast programme, not a session — excluded. Race green flag
  13:13 ET.
- Oval weekends list "HIGH LINE PRACTICE" and "FINAL PRACTICE"
  (Phoenix, WWTR, Nashville) and Laguna Seca lists a Saturday
  "FINAL PRACTICE" — compiled as kinds HLP / FP.

## Session times — 2027

No Weekend Schedule PDFs were posted for any 2027 round at build
time (probed 2026-12-18: the 2027 URL pattern returns the
page-not-found page for every round tried, incl. St. Petersburg
and the Indianapolis 500). All 18 rounds therefore ship race-only
with `time: null` (TBD) from the Wikipedia 2027 calendar; sessions
are added per round as each PDF lands. The Kansas round's race
name is literally "TBA" in the source (kept, not invented).
