#!/usr/bin/env python3
"""Build the open-sports-data/indycar dataset (json/<season>.json +
results/<season>.json) from the qualifying sources:

  * Race calendars + winners: English Wikipedia season articles
    (CC BY-SA 4.0), one per season, 1996 -> current. The lineage is
    ONE competition (GP2->F2 precedent): the 1996 and 1996-97 Indy
    Racing League seasons, the 1998-2002 Indy Racing League and the
    IndyCar Series from 2003. CART (1979-2007) is a separate series
    and is NOT included.
  * Session times (2026 forward): own CC0 compilation of the
    official indycar.com Weekend Schedule PDFs (facts only: session
    names, days and start times, transcribed per round; the URL of
    every PDF is recorded in SOURCES.md). PDF times are LOCAL track
    times (each PDF states its zone); they are converted to UTC
    here, which is what the JSON stores (motogp schema).
    The RACE time is the green-flag time printed beside the lap
    count when the PDF gives one, else the race block's start time.
  * Indianapolis 500: bespoke template (see INDY500_2026 below and
    SOURCES.md) — two weeks of practice/qualifying do not fit the
    regular weekend shape.

Cancelled / abandoned races (no winner in the Wikipedia results
table) are excluded from the dataset and listed in SOURCES.md:
Charlotte 1999, Detroit 2009, Las Vegas 2011, Qingdao 2012,
Brasilia 2015, Toronto 2021.

Usage: python3 build_dataset.py [--wiki-dir DIR] [--pdf-dir DIR]
  Without local caches it fetches the Wikipedia articles and the
  PDFs itself. Requires pdftotext (poppler) for the PDFs.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.expanduser("~/workspace/sportcal-sync"))
import _history_parser as hp
import _pdf_parser as pp

UA = {"User-Agent": "SportCal/1.0 (https://sportcal.github.io/; "
                    "contact via GitHub sportcal)"}
WIKI_API = ("https://en.wikipedia.org/w/api.php?action=parse&page={page}"
            "&prop=wikitext&format=json&formatversion=2&redirects=1")

SEASON_ARTICLES = (
    [("1996", "1996 Indy Racing League", 1996, None),
     ("1996-97", "1996\u201397 Indy Racing League", 1996, 1996)]
    + [(str(y), f"{y} Indy Racing League", y, None)
       for y in range(1998, 2003)]
    + [(str(y), f"{y} IndyCar Series", y, None)
       for y in range(2003, 2028)])

# Official indycar.com Weekend Schedule PDFs, 2026 (verified live
# 2026-12-18; the highest published revision of each). Round 16-17
# (Milwaukee double-header) share one PDF. See SOURCES.md.
PDF_URLS_2026 = {
    1: "https://www.indycar.com/-/media/Files/2026/NICS/01-STP/indycar-weekendschedule-STP26.pdf",
    2: "https://www.indycar.com/-/media/Files/2026/NICS/02-PHX/indycar-weekendschedule-PHX26.pdf",
    3: "https://www.indycar.com/-/media/Files/2026/NICS/03-ARL/indycar-weekendschedule-v2-ARL26.pdf",
    4: "https://www.indycar.com/-/media/Files/2026/NICS/04-ALA/indycar-weekendschedule-v2-ALA26.pdf",
    5: "https://www.indycar.com/-/media/Files/2026/NICS/05-LB/indycar-weekendschedule-v2-LB26.pdf",
    6: "https://www.indycar.com/-/media/Files/2026/NICS/06-IMSRC/indycar-weekendschedule-v2-IMSRC26.pdf",
    7: "https://www.indycar.com/-/media/Files/2026/NICS/07-500/indycar-weekendschedule-v4-26I500.pdf",
    8: "https://www.indycar.com/-/media/Files/2026/NICS/08-DET/indycar-weekendschedule-DET26.pdf",
    9: "https://www.indycar.com/-/media/Files/2026/NICS/09-STL/indycar-weekendschedule-v2-STL26.pdf",
    10: "https://www.indycar.com/-/media/Files/2026/NICS/10-RA/indycar-weekendschedule-v2-RA26.pdf",
    11: "https://www.indycar.com/-/media/Files/2026/NICS/11-MID/indycar-weekendschedule-v2-MID26.pdf",
    12: "https://www.indycar.com/-/media/Files/2026/NICS/12-NSH/indycar-weekendschedule-v4-NSH26.pdf",
    13: "https://www.indycar.com/-/media/Files/2026/NICS/13-POR/indycar-weekendschedule-POR26.pdf",
    14: "https://www.indycar.com/-/media/Files/2026/NICS/14-MRKM/indycar-weekendschedule-v3-MRKM26.pdf",
    15: "https://www.indycar.com/-/media/Files/2026/NICS/15-WASH/indycar-weekendschedule-v2-WASH26.pdf",
    16: "https://www.indycar.com/-/media/Files/2026/NICS/16-17-MIL/indycar-weekendschedule-v5-MIL26.pdf",
    18: "https://www.indycar.com/-/media/Files/2026/NICS/18-LAG/indycar-weekendschedule-v5-LAG26.pdf",
}

# Indianapolis 500, 2026 — hand-compiled from the official Track
# Activity Schedule PDF (07-500, v4; all times local Eastern,
# converted to UTC here). The PDF's own session names map to the
# bespoke kinds as follows: PRACTICE 1..7 (Tue/Wed/Thu/Fri week 1,
# Sun, Mon) -> P1..P7; PRACTICE 5 (Sat) was CANCELLED (weather) —
# kept as a date-only session; "ALL CARS (ONE ATTEMPT ONLY)" (Sun,
# the postponed Day 1 qualifying) -> Q1; "TOP 12 QUALIFYING" (Sun,
# with the Firestone Fast 6 immediately after) -> Q2;
# "PRACTICE 8 – FINAL PRACTICE" (Miller Lite Carb Day) -> CARB.
INDY500_2026 = [
    ("P1", "Practice 1", "2026-05-12", "16:00"),
    ("P2", "Practice 2", "2026-05-13", "16:00"),
    ("P3", "Practice 3", "2026-05-14", "16:00"),
    ("P4", "Practice 4", "2026-05-15", "16:00"),
    ("P5", "Practice 5", "2026-05-16", None),
    ("P6", "Practice 6", "2026-05-17", "13:30"),
    ("Q1", "Qualifying 1", "2026-05-17", "16:00"),
    ("Q2", "Qualifying 2", "2026-05-17", "20:30"),
    ("P7", "Practice 7", "2026-05-18", "17:00"),
    ("CARB", "Carb Day Final Practice", "2026-05-22", "15:00"),
    ("RACE", "Race", "2026-05-24", "16:45"),
]

# Sonsio Grand Prix 2026 (round 6): the final Weekend Schedule PDF
# carries an 11:30 AM ET Saturday block with a broadcast channel
# but its session-name text did not survive the PDF text layer;
# the official IndyCar Fast Facts for the event list the Saturday
# 11:30 AM session as the Warmup (it was later cancelled for
# weather — theapex.racing race report). Compiled as scheduled.
SONSIO_2026_WUP = ("WUP", "Warm Up", "2026-05-09", "15:30")

NON_SESSION_NAMES = {"PRE-RACE SHOW", "PRE RACE SHOW"}

# Canonical display names per session kind (must match
# gen_indycar_opensports.SESSIONS); the PDFs' own capitalisation /
# pluralisation varies, the dataset stores the canonical form.
DISPLAY_BY_KIND = {
    "P1": "Practice 1", "P2": "Practice 2", "P3": "Practice 3",
    "P4": "Practice 4", "P5": "Practice 5", "P6": "Practice 6",
    "P7": "Practice 7", "Q": "Qualifying", "Q1": "Qualifying 1",
    "Q2": "Qualifying 2", "WUP": "Warm Up", "FP": "Final Practice",
    "HLP": "High-Line Practice", "CARB": "Carb Day Final Practice",
    "RACE": "Race",
}

COUNTRY_BY_LOCATION = [
    ("Japan", "JP"), ("Brazil", "BR"), ("Australia", "AU"),
    ("Ontario", "CA"), ("Alberta", "CA"), ("British Columbia", "CA"),
    ("Quebec", "CA"), ("Québec", "CA"), ("Mexico", "MX"),
    ("Spain", "ES"), ("Barcelona", "ES"), ("Catalonia", "ES"),
    ("China", "CN"),
]


def country_of(location):
    for key, code in COUNTRY_BY_LOCATION:
        if key in location:
            return code
    return "US"


def city_of(location):
    return location.split(",")[0].strip()


def fetch_wikitext(title, wiki_dir):
    if wiki_dir:
        fn = os.path.join(wiki_dir, title.replace(" ", "_")
                          .replace("\u2013", "-") + ".txt")
        if os.path.exists(fn):
            with open(fn, encoding="utf-8") as fh:
                return fh.read()
    url = WIKI_API.format(page=urllib.parse.quote(title))
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["parse"]["wikitext"]


def get_pdf(round_no, pdf_dir):
    if pdf_dir:
        fn = os.path.join(pdf_dir, f"2026-r{round_no:02d}.pdf")
        if os.path.exists(fn):
            return fn
    url = PDF_URLS_2026[round_no]
    fn = f"/tmp/indycar-2026-r{round_no:02d}.pdf"
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as resp, \
            open(fn, "wb") as fh:
        fh.write(resp.read())
    return fn


def suffix_double_headers(events):
    """Events sharing a name at the same track on nearby dates are
    a double-header: suffix ' - Race 1' / ' - Race 2' (gen_motor
    precedent, keeps slugs/UIDs distinct for same-day pairs)."""
    groups = {}
    for e in events:
        groups.setdefault(e["name"], []).append(e)
    for name, group in groups.items():
        if len(group) == 2:
            d0 = date.fromisoformat(group[0]["date"])
            d1 = date.fromisoformat(group[1]["date"])
            if abs((d1 - d0).days) <= 3:
                group[0]["name"] = name + " - Race 1"
                group[1]["name"] = name + " - Race 2"
    return events


def build_season(label, title, year, split, wiki_dir, pdf_dir):
    wt = fetch_wikitext(title, wiki_dir)
    events = hp.parse_schedule(wt, year, split)
    if events is None:
        raise ValueError(f"{label}: schedule parse failed")
    results = hp.parse_results(wt)
    hp.align(events, results)
    events = suffix_double_headers(events)
    rounds = []
    results_doc = {"competition": "IndyCar Series", "season": label,
                   "license": "CC0-1.0", "rounds": []}
    for e in events:
        res = e.get("result") or {}
        winner = res.get("winner")
        if year <= 2025 and not winner:
            continue  # cancelled/abandoned: excluded (SOURCES.md)
        rnd = {"round": len(rounds) + 1,
               "grand_prix": e["name"],
               "circuit": e["track"],
               "location": city_of(e["location"]),
               "country": country_of(e["location"]),
               "official_name": e["name"],
               "sessions": [{"session": "RACE", "display": "Race",
                             "date": e["date"], "time": None}]}
        if winner:
            rnd["result"] = {"winner": winner,
                             "team": res.get("team", "")}
            results_doc["rounds"].append(
                {"round": rnd["round"], "grand_prix": e["name"],
                 "date": e["date"], "winner": winner,
                 "team": res.get("team", "")})
        rounds.append(rnd)
    doc = {"competition": "IndyCar Series", "season": label,
           "license": "CC0-1.0", "rounds": rounds}
    return doc, results_doc


def add_2026_sessions(doc, pdf_dir):
    by_round = {r["round"]: r for r in doc["rounds"]}
    for round_no, url in sorted(PDF_URLS_2026.items()):
        if round_no == 7:
            continue  # bespoke template below
        path = get_pdf(round_no, pdf_dir)
        sessions, notes, _tz = pp.parse_pdf(path, 2026)
        sessions = [s for s in sessions
                    if s["display"].upper() not in NON_SESSION_NAMES]
        for s in sessions:
            s.pop("_local", None)
            s["display"] = DISPLAY_BY_KIND[s["session"]]
        if round_no == 16:
            # one PDF, two rounds: Fri practice + Sat qualifying +
            # Sat race belong to round 16; the Sunday race is
            # round 17 (the Sunday warmup is absent from the final
            # PDF revision and is not compiled).
            r16 = [s for s in sessions if s["date"] <= "2026-08-29"]
            r17 = [s for s in sessions if s["session"] == "RACE"
                   and s["date"] >= "2026-08-30"]
            r16.sort(key=lambda s: (s["date"], s["time"] or ""))
            by_round[16]["sessions"] = r16
            by_round[17]["sessions"] = r17
            continue
        sessions.sort(key=lambda s: (s["date"], s["time"] or ""))
        if round_no == 6:
            sessions.append({"session": SONSIO_2026_WUP[0],
                             "display": SONSIO_2026_WUP[1],
                             "date": SONSIO_2026_WUP[2],
                             "time": SONSIO_2026_WUP[3]})
            sessions.sort(key=lambda s: (s["date"], s["time"] or ""))
        by_round[round_no]["sessions"] = sessions
    indy = [{"session": k, "display": d, "date": dt, "time": t}
            for k, d, dt, t in INDY500_2026]
    by_round[7]["sessions"] = indy
    return doc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wiki-dir", default=None)
    ap.add_argument("--pdf-dir", default=None)
    args = ap.parse_args()
    os.makedirs(os.path.join(REPO, "json"), exist_ok=True)
    os.makedirs(os.path.join(REPO, "results"), exist_ok=True)
    for label, title, year, split in SEASON_ARTICLES:
        doc, results_doc = build_season(label, title, year, split,
                                        args.wiki_dir, args.pdf_dir)
        if label == "2026":
            doc = add_2026_sessions(doc, args.pdf_dir)
        for sub, d in (("json", doc), ("results", results_doc)):
            path = os.path.join(REPO, sub, f"{label}.json")
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(d, fh, indent=2, ensure_ascii=False)
                fh.write("\n")
        nsess = sum(len(r["sessions"]) for r in doc["rounds"])
        print(f"{label}: {len(doc['rounds'])} rounds, "
              f"{nsess} sessions -> json/{label}.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
