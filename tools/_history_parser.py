import re, sys, json
sys.path.insert(0,"/home/hatch/workspace/sportcal-sync")
import gen_motor as gm
from datetime import date

MONTHS={m:i+1 for i,m in enumerate(["January","February","March","April","May","June","July","August","September","October","November","December"])}

def clean(raw): return gm.clean_cell(raw or "")

def split_cells(rowtxt):
    cells=[]
    for line in rowtxt.split("\n"):
        line=line.rstrip()
        if not line or line.startswith("{|") or line.startswith("|-") or line.startswith("|}"): continue
        if line[0] not in "!|": continue
        is_h = line[0]=="!"
        for p in re.split(r"\|\||!!", line[1:]):
            cells.append((is_h, p.strip()))
    return cells

def cell_value(raw):
    p=raw
    m=re.match(r'^\s*(?:[\w-]+="[^"]*"\s*)+\|(.*)$', p, re.S)
    if m: p=m.group(1)
    elif re.match(r'^\s*[\w-]+=[^|]*\|', p) and '{{' not in p.split("|")[0]:
        p=p.split("|",1)[1]
    elif re.match(r'^\s*[a-zA-Z-]+\|', p) and '{{' not in p.split("|")[0] and '[[' not in p.split("|")[0]:
        p=p.split("|",1)[1]
    return clean(p)

def cell_colspan(raw):
    m=re.search(r'colspan="?(\d+)', raw)
    return int(m.group(1)) if m else 1

def all_tables(sec):
    return re.findall(r"\{\|.*?\n\|\}", sec, re.S)

def table_rows(table, expand=False):
    chunks=re.split(r"\n\|-", table)
    rows=[]
    for ch in chunks:
        cells=split_cells(ch)
        if not cells: continue
        if expand:
            exp=[]
            for is_h,raw in cells:
                exp.append((is_h,raw))
                for _ in range(cell_colspan(raw)-1):
                    exp.append((is_h,""))
            cells=exp
        rows.append(cells)
    return rows

def section(wt, title):
    m=re.search(r"==\s*"+title+r"\s*==(.*?)(?=\n==[^=]|\Z)", wt, re.S)
    if m: return m.group(1)
    m=re.search(r"==[^=\n]*"+title+r"[^=\n]*==(.*?)(?=\n==[^=]|\Z)", wt, re.S)
    return m.group(1) if m else None

def parse_date(txt, year, split=None):
    txt=clean(txt)
    m=re.search(r"([A-Za-z]+)\s+(\d{1,2})", txt)
    if not m: return None
    mon=MONTHS.get(m.group(1))
    if mon is None: return None
    y=year
    if split is not None: y = split if mon>=8 else split+1
    try: return date(y,mon,int(m.group(2)))
    except ValueError: return None

def parse_schedule(wt, year, split=None):
    sec=section(wt,"Schedule")
    if sec is None: return None
    rows=None; hdr_idx=None
    for t in all_tables(sec):
        cand=table_rows(t, expand=True)
        for i,r in enumerate(cand):
            hdr=[cell_value(v).lower() for _,v in r]
            if any("date" in h for h in hdr) and any("track" in h for h in hdr):
                rows=cand; hdr_idx=i; break
        if rows is not None: break
    if rows is None: return None
    hdr=[cell_value(v).lower() for _,v in rows[hdr_idx]]
    def col(*names):
        for i,h in enumerate(hdr):
            if any(n==h or n in h for n in names): return i
        return None
    ci_rd=col("rnd","rd.","round","rd"); ci_date=col("date"); ci_name=col("race name","race")
    ci_track=col("track"); ci_loc=col("location")
    if ci_date is None or ci_name is None or ci_track is None: return None
    events=[]; carry={}
    for cells in rows[hdr_idx+1:]:
        vals=[cell_value(v) for _,v in cells]
        if 0 < len(vals) < len(hdr):
            # short row: middle cells are rowspan'd from the row
            # above; a trailing Time column may still be present
            missing=len(hdr)-len(vals)
            if "time" in hdr[-1] and re.search(r"\d{1,2}(:\d{2})?\s*[ap]\.?m\.?|\d{1,2}:\d{2}", vals[-1], re.I):
                vals=vals[:-1]+[""]*missing+vals[-1:]
            else:
                vals=vals+[""]*missing
        def get(ci,key):
            if ci is None: return carry.get(key,"")
            if ci < len(vals) and vals[ci]: return vals[ci]
            return carry.get(key,"")
        if vals and vals[0] in ("A","B") and len(vals) < len(hdr):
            vals=[""]+vals
        rd=vals[ci_rd] if (ci_rd is not None and ci_rd < len(vals)) else ""
        # continuation row: only an Rd cell (rowspan'd DH second race)
        if len(vals)<=2 and rd and events and ci_date is not None and len(vals)<=ci_date:
            prev=events[-1]
            events.append({"round":len(events)+1,"label":rd,"date":prev["date"],
                           "name":prev["name"],"track":prev["track"],
                           "location":prev["location"],"cont":True})
            continue
        date_txt=vals[ci_date] if (ci_date is not None and ci_date < len(vals)) else ""
        d=parse_date(date_txt, year, split) if date_txt else None
        name=get(ci_name,"name"); track=re.sub(r"^[ORS]\s+","",get(ci_track,"track"))
        loc=get(ci_loc,"location")
        if re.fullmatch(r"\d{1,2}(:\d{2})?\s*[ap]\.?m\.?", loc or "", re.I) and carry.get("location"):
            loc=carry["location"]
        if re.fullmatch(r"\d{1,2}(:\d{2})?\s*[ap]\.?m\.?", name or "", re.I) and carry.get("name"):
            # a DH second row whose name cell holds only its start
            # time (2027 Milwaukee): the name is rowspan'd above
            name=carry["name"]
        if name: carry["name"]=name
        if track: carry["track"]=track
        if loc: carry["location"]=loc
        if d is None or not name or not track: continue
        name=re.sub(r"\s*\(see below\)\s*","",name).strip()
        events.append({"round":len(events)+1,"label":rd,"date":d.isoformat(),
                       "name":name,"track":track,"location":loc})
    if split is not None and events:
        y=split; prev_month=None
        for e in events:
            mon=int(e["date"][5:7])
            if prev_month is not None and mon < prev_month - 6: y+=1
            e["date"]=f"{y}{e['date'][4:]}"
            prev_month=mon
    return events

def parse_results(wt):
    """Ordered [{race, winner, team}] — winner None when the row has
    no winner (cancelled/abandoned race)."""
    sec=section(wt,"Results")
    if sec is None: return []
    rows=None
    for t in all_tables(sec):
        cand=table_rows(t, expand=True)
        if cand and any("winner" in cell_value(v).lower() for _,v in cand[0]):
            rows=cand; break
    if rows is None: return []
    wcol=None
    for i,(is_h,raw) in enumerate(rows[0]):
        if "winner" in cell_value(raw).lower():
            wcol=i; break
    if wcol is None: return []
    out=[]
    for cells in rows[1:]:
        vals=[cell_value(v) for _,v in cells]
        if not vals: continue
        label=vals[0]
        if label in ("R1","R2","A","B") and len(vals) < len(rows[0]):
            vals=[""]+vals; label=""
        race=vals[1] if len(vals)>1 else ""
        if not (label.isdigit() or label in ("A","B","NC","R1","R2") or (label=="" and vals[1] in ("R1","R2","A","B"))): continue
        if wcol>=len(vals): continue
        drv=re.sub(r"\s*\{\{.*$","",vals[wcol]).strip()
        team=vals[wcol+1] if wcol+1<len(vals) else ""
        out.append({"label":label,"race":race,
                    "winner":drv or None,"team":team if drv else ""})
    return out

STOP={"indy","grand","prix","the","of","at","race","series","presented","by","running","mile","500","300","200","250","400","600","100","indycar","championship","world","firestone","honda","toyota","chevrolet"}
def tokens(s):
    s=re.sub(r"[^a-z0-9 ]"," ", (s or "").lower())
    return {w for w in s.split() if len(w)>2 and w not in STOP}

def matches(ev, res):
    et=tokens(ev["name"]+" "+ev["track"]+" "+ev["location"])
    rt=tokens(res["race"])
    if not rt: return False
    return len(rt & et) >= 1

def align(events, results):
    for ev in events: ev["result"]=None
    used=set()
    # pass 1: unique token matches (handles rescheduled races listed
    # out of order and split-field weekends)
    changed=True
    while changed:
        changed=False
        for ri,res in enumerate(results):
            if ri in used: continue
            cands=[ev for ev in events if ev["result"] is None
                   and ev.get("label")!="C" and matches(ev,res)]
            if len(cands)==1:
                cands[0]["result"]=res; used.add(ri); changed=True
    # pass 2: order zip for the rest
    ri=0
    for ev in events:
        if ev["result"] is not None or ev.get("label")=="C": continue
        while ri<len(results) and ri in used: ri+=1
        if ri>=len(results): break
        ev["result"]=results[ri]; used.add(ri); ri+=1
    return len(used)

if __name__=="__main__":
    import glob,os
    out={}
    for fn in sorted(glob.glob("/tmp/indycar-build/wiki/*.txt")):
        base=os.path.basename(fn)[:-4]
        if base.startswith(("2026","2027")): continue
        wt=open(fn).read()
        m=re.match(r"(\d{4})(?:-(\d{2}))?_", base)
        year=int(m.group(1)); split=year if m.group(2) else None
        ev=parse_schedule(wt, year, split)
        res=parse_results(wt)
        if ev is None:
            print(base,"SCHEDULE FAIL"); continue
        used=align(ev,res)
        withwin=sum(1 for e in ev if e["result"] and e["result"]["winner"])
        print(f"{base}: races={len(ev)} results_rows={len(res)} used={used} with_winner={withwin} "
              f"no_result={[e['name'][:28] for e in ev if not (e['result'] and e['result']['winner'])]}")
        out[base]=ev
    json.dump(out, open("/tmp/indycar-build/history_raw.json","w"), indent=1, default=str)
