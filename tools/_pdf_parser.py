import re, subprocess, sys
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

TZMAP={"Eastern":"America/New_York","Central":"America/Chicago",
"Mountain":"America/Denver","Mountain Standard":"America/Phoenix",
"Pacific":"America/Los_Angeles","Atlantic":"America/Halifax"}
MONTHS={m:i+1 for i,m in enumerate(["JANUARY","FEBRUARY","MARCH","APRIL","MAY","JUNE","JULY","AUGUST","SEPTEMBER","OCTOBER","NOVEMBER","DECEMBER"])}
TIME_RE=re.compile(r"(\d{1,2}):(\d{2})\s*(AM|PM)")
NAME_MAP={"PRACTICE 1":"P1","PRACTICE 2":"P2","PRACTICE 3":"P3",
"PRACTICE":"P1","QUALIFYING":"Q","QUALIFICATIONS":"Q","WARMUP":"WUP",
"WARM UP":"WUP","FINAL PRACTICE":"FP","HIGH LINE PRACTICE":"HLP",
"FINAL WARMUP":"WUP","WARM UP PRACTICE":"WUP"}

def norm_time_token(tok):
    return tok.replace("O","0").replace("o","0")

def find_times(line):
    out=[]
    for m in TIME_RE.finditer(line.replace("OO","00")):
        raw=m.group(0)
        fixed=re.sub(r"[Oo](?=\d)|(?<=\d)[Oo]", "0", raw)
        mm=TIME_RE.match(fixed)
        if mm:
            out.append((int(mm.group(1)), int(mm.group(2)), mm.group(3), m.start()))
    return out

def to_24(h, mi, ap):
    if ap=="AM": h = 0 if h==12 else h
    else: h = 12 if h==12 else h+12
    return f"{h:02d}:{mi:02d}"

def parse_pdf(path, year=2026):
    txt=subprocess.run(["pdftotext","-layout",path,"-"],capture_output=True,text=True).stdout
    mtz=re.search(r"All times local \(([^)]+)\)", txt)
    tzname=mtz.group(1).strip() if mtz else None
    tz=TZMAP.get(tzname)
    if tz is None: raise ValueError(f"{path}: unknown tz {tzname!r}")
    z=ZoneInfo(tz)
    # split into day sections
    day_re=re.compile(r"^(MONDAY|TUESDAY|WEDNESDAY|THURSDAY|FRIDAY|SATURDAY|SUNDAY),\s+([A-Z]+)\s+(\d{1,2})\b", re.M)
    parts=day_re.split(txt)
    # parts: [pre, weekday, month, day, body, weekday, month, day, body, ...]
    sessions=[]
    notes=[]
    for i in range(1, len(parts)-3, 4):
        mon=MONTHS[parts[i+1]]; day=int(parts[i+2]); body=parts[i+3]
        d=date(year, mon, day)
        lines=body.split("\n")
        # find NTT block starts; a block may be preceded by orphan time lines
        blocks=[]
        cur=None
        pending=[]
        def is_time_only(s):
            s=s.strip()
            if not s: return False
            if re.search(r"[A-Za-z]{4,}", s.replace("SIRIUSXM","").replace("LIVE","")): return False
            return bool(TIME_RE.search(s))
        for ln in lines:
            if "NTT INDYCAR SERIES" in ln and "RADIO" not in ln and "BROADCASTS" not in ln:
                cur={"lines":[ln], "pre":[p for p in pending if is_time_only(p)]}
                blocks.append(cur); pending=[]
            elif cur is not None:
                cur["lines"].append(ln)
            else:
                if is_time_only(ln):
                    pending.append(ln)
                elif ln.strip():
                    pending=[]
        for b in blocks:
            blines=b["pre"]+b["lines"]
            text="\n".join(blines)
            if "RESUMING" in text:
                notes.append(f"{d}: continuation block skipped (resumed race)")
                continue
            # times: exclude (LIVE: ...) parentheticals
            text_nolive=re.sub(r"\(LIVE:[^)]*\)","",text)
            times=[]
            for ln in text_nolive.split("\n"):
                times += [(ln, t) for t in find_times(ln)]
            # session name: first all-caps-ish line that is not series/channel/header
            name=None; laps_time=None
            for ln in b["lines"]:
                s=ln.strip()
                if not s: continue
                if "NTT INDYCAR SERIES" in s: continue
                if "INDY NXT" in s: continue
                if s in ("BROADCAST","START","CHANNEL","WEEKEND SCHEDULE"): continue
                if s.startswith("SIRIUSXM") or s.startswith("FOLLOW US"): continue
                if TIME_RE.fullmatch(re.sub(r"[Oo]","0",s)): continue
                m=re.search(r"\((\d+)\s*LAPS?\)", s)
                if m:
                    tt=find_times(s)
                    if tt: laps_time=tt[-1]
                    continue
                s2=re.sub(r"\s+\d{1,2}:\d{2}\s*(AM|PM).*$","",s)
                s2=re.sub(r"\s+(SIRIUSXM|FS1|FS2|FOX|NBC|USA|PEACOCK).*$","",s2).strip()
                if re.match(r"^[A-Z0-9][A-Z0-9 \'\-\.\&\/\(\)]+$", s2) and len(s2)>2:
                    name=s2; break
            if name is None:
                notes.append(f"{d}: NTT block with times {[t for _,t in times]} but no readable name")
                continue
            if name in ("PRE-RACE SHOW","PRE RACE SHOW"):
                notes.append(f"{d}: pre-race show block skipped (not a session)")
                continue
            kind=NAME_MAP.get(name)
            if kind is None:
                kind="RACE"  # race-name block
            start=None
            if kind=="RACE":
                if laps_time: start=laps_time
                elif times: start=times[-1][1]
            else:
                if times: start=times[0][1]
            if start is None:
                sessions.append({"session":kind,"display":name.title(),"date":d.isoformat(),"time":None})
                notes.append(f"{d}: {name} has no time")
                continue
            h,mi,ap,_=start
            local=datetime(d.year,d.month,d.day,int(to_24(h,mi,ap)[:2]),int(to_24(h,mi,ap)[3:]))
            utc=local.replace(tzinfo=z).astimezone(ZoneInfo("UTC"))
            sessions.append({"session":kind,"display":name.title() if kind!="RACE" else "Race",
                             "date":utc.date().isoformat(),"time":utc.strftime("%H:%M"),
                             "_local":f"{d.isoformat()} {to_24(h,mi,ap)} {tzname}"})
    return sessions, notes, tzname

if __name__=="__main__":
    import glob, os
    for fn in sorted(glob.glob("/tmp/indycar-build/pdfs/2026-r*.pdf")):
        try:
            ss,notes,tz=parse_pdf(fn)
        except Exception as ex:
            print(os.path.basename(fn), "FAIL", ex); continue
        print(f"== {os.path.basename(fn)} tz={tz}")
        for s in ss: print("   ", s["session"], s["date"], s["time"], s.get("_local",""))
        for n in notes: print("    NOTE:", n)
