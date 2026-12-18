"""CART / Champ Car season-article parser (Wikipedia CC BY-SA 4.0).

The CART-era season articles (1979-2003) and the Champ Car World
Series articles (2004-2007) use a different table dialect from the
IRL/IndyCar ones parsed by _history_parser.py:

  * the schedule table's venue column is headed "Circuit" (or
    "Track") and the race column "Name" / "Race Name" / "Race";
  * twin races share one schedule row through rowspan=2 cells, the
    second round's row carrying only its round number;
  * the results table's winner columns are headed "Winning driver" /
    "Winning team", or form a two-row header ("Race winner" spanning
    Driver | Team | Chassis | Engine sub-columns).

This module expands each wikitable into a full grid (colspan AND
rowspan aware, reusing _history_parser's cell machinery) and reads
the schedule and the results off the grid. Alignment between the
two tables is _history_parser.align over race names (the tables
number their rounds differently whenever a race is cancelled
mid-sequence, so the printed round numbers are NOT a join key).
"""
import re
import sys

sys.path.insert(0, "/home/hatch/workspace/sportcal-sync")
sys.path.insert(0, "/home/hatch/workspace/open-sports-data/indycar/tools")
import _history_parser as hp


def _rowspan(raw):
    m = re.search(r'rowspan="?(\d+)', raw or "")
    return int(m.group(1)) if m else 1


def table_grid(table):
    """Expand one wikitext table into a grid of plain-text values.

    Returns a list of rows; each row is a list of cell values with
    colspan/rowspan cells replicated across the positions they
    cover. Header rows are the rows whose first cell is a header
    cell in the source; the caller detects them by content.
    """
    grid = []
    pending = {}  # col -> [rows_left, value]
    for n_chunk, chunk in enumerate(re.split(r"\n\|-", table)):
        cells = hp.split_cells(chunk)
        if n_chunk == 0:
            # drop the "|+ caption" pseudo-cell of the first chunk,
            # which would otherwise shift the header row one column
            # right of the data rows
            cells = [(h, raw) for h, raw in cells
                     if not raw.strip().startswith("+")]
        if not cells:
            continue
        row = []
        col = 0

        def fill_pending(upto=None):
            nonlocal col
            while col in pending and pending[col][0] > 0:
                while len(row) <= col:
                    row.append("")
                row[col] = pending[col][1]
                pending[col][0] -= 1
                if pending[col][0] == 0:
                    del pending[col]
                col += 1
                if upto is not None and col >= upto:
                    break

        for _is_h, raw in cells:
            fill_pending()
            cs = hp.cell_colspan(raw)
            rs = _rowspan(raw)
            val = hp.cell_value(raw)
            for k in range(cs):
                while len(row) <= col:
                    row.append("")
                row[col] = val
                if rs > 1:
                    pending[col] = [rs - 1, val]
                col += 1
        fill_pending()
        # trailing columns still covered by a rowspan from above
        if pending:
            fill_pending(upto=max(pending) + 1)
        if any(v.strip() for v in row):
            grid.append(row)
    width = max((len(r) for r in grid), default=0)
    for r in grid:
        r.extend([""] * (width - len(r)))
    return grid


def _find_table(sec, want):
    """First table in the section whose grid has a header row
    satisfying want(header_values_lower). Returns (grid, hdr_idx)."""
    if sec is None:
        return None, None
    for t in hp.all_tables(sec):
        grid = table_grid(t)
        for i, row in enumerate(grid):
            hdr = [v.strip().lower() for v in row]
            if want(hdr):
                return grid, i
    return None, None


def _col(hdr, *names, contains=False):
    for i, h in enumerate(hdr):
        for n in names:
            if (n in h) if contains else (h == n):
                return i
    return None


def parse_cart_schedule(wt, year):
    """[{round, label, date, name, track, location}] from the
    Schedule section, or None when no schedule table is found."""
    sec = hp.section(wt, "Schedule")

    def want(hdr):
        return (any("date" in h for h in hdr)
                and any(h in ("circuit", "track") or "circuit" in h
                        or h == "track" for h in hdr)
                and any("name" in h or h == "race" for h in hdr))

    grid, hi = _find_table(sec, want)
    if grid is None:
        # some early articles head the section "Schedule and results"
        sec = hp.section(wt, "Schedule and results")
        grid, hi = _find_table(sec, want)
    if grid is None:
        return None
    hdr = [v.strip().lower() for v in grid[hi]]
    ci_rd = _col(hdr, "rd", "rnd", "rd.", "round")
    ci_date = next((i for i, h in enumerate(hdr) if "date" in h), None)
    ci_name = _col(hdr, "race name", "name", "race", "event")
    ci_track = next((i for i, h in enumerate(hdr)
                     if "circuit" in h or h == "track"), None)
    ci_loc = _col(hdr, "location", "city/location", "city",
                  contains=True)
    if ci_date is None or ci_name is None or ci_track is None:
        return None
    events = []
    for row in grid[hi + 1:]:
        rd = row[ci_rd] if ci_rd is not None else ""
        name = row[ci_name].strip()
        track = re.sub(r"^[ORS]\s+", "", row[ci_track].strip())
        d = hp.parse_date(row[ci_date], year) if row[ci_date] else None
        if d is None or not name or not track:
            continue
        name = re.sub(r"\s*\(see below\)\s*", "", name).strip()
        name = name.rstrip("*†").strip()  # footnote glyphs the
        # schedule tables hang on a race name (e.g. the 1990
        # "Indianapolis 500*")
        events.append({"round": len(events) + 1,
                       "label": rd.strip(),
                       "date": d.isoformat(), "name": name,
                       "track": track,
                       "location": row[ci_loc].strip()
                       if ci_loc is not None else ""})
    return events or None


def parse_cart_results(wt):
    """(entries, cancelled) from the Results section.

    entries: the winner-bearing rows in table order, as
    {"race", "winner", "team"} dicts in _history_parser.align's
    input shape. cancelled: the race names of the rows that carry
    no winner (a race cancelled before or on race day — the cell
    often literally says "Race cancelled …").

    Alignment is by race name/order, NOT by the printed round
    numbers: the two tables number differently whenever a race is
    cancelled mid-sequence (2001: the results table numbers the
    cancelled Texas race as round 3, the schedule labels it "C"
    and numbers Nazareth 3).
    """
    sec = hp.section(wt, "Results")
    if sec is None:
        return [], []

    def want(hdr):
        return any("winner" in h or "winning" in h for h in hdr)

    grid, hi = _find_table(sec, want)
    if grid is None:
        return [], []
    hdr = [v.strip().lower() for v in grid[hi]]
    # two-row header? (sub-header row of Driver/Team/Chassis/Engine)
    sub = []
    if hi + 1 < len(grid):
        cand = [v.strip().lower() for v in grid[hi + 1]]
        if "driver" in cand and ("team" in cand or "chassis" in cand):
            sub = cand
    win_col = next((i for i, h in enumerate(hdr)
                    if "winner" in h or "winning" in h), None)
    if win_col is None:
        return [], []
    if sub:
        drv_col = sub.index("driver") if "driver" in sub else win_col
        team_col = sub.index("team") if "team" in sub else None
        first_data = hi + 2
    else:
        drv_col = win_col
        team_col = next((i for i, h in enumerate(hdr)
                         if "team" in h and i >= drv_col), None)
        first_data = hi + 1
    ci_race = _col(hdr, "race name", "race", "event")
    entries, cancelled = [], []
    for row in grid[first_data:]:
        if drv_col >= len(row):
            continue
        race = row[ci_race].strip() if ci_race is not None else ""
        drv = re.sub(r"\s*\{.*$", "", row[drv_col]).strip()
        if drv and re.search(r"cancel|abandon", drv, re.I):
            drv = ""  # e.g. Fontana 2003: "Race cancelled due to
            # wildfires" sits in the winner cell — not a winner
        if not drv:
            if race:
                cancelled.append(race)
            continue
        team = (row[team_col].strip()
                if team_col is not None and team_col < len(row)
                else "")
        entries.append({"label": "", "race": race,
                        "winner": drv, "team": team})
    return entries, cancelled


def align_cart(events, entries):
    """Attach results entries to schedule events with
    _history_parser.align (unique token matches first, then an
    order zip — the machinery the IRL build validated). The caller
    removes the schedule's "C" (cancelled) and "NC"
    (non-championship) rows first; align also skips label "C"."""
    hp.align(events, entries)
    return events
