"""Complete, paired pipeline populations only. All amounts are integer USD cents."""
import csv
from datetime import date, datetime
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import re
import sqlite3

HOME = Path(__file__).resolve().parent
VERSION = "weekly-definition-change-v1"
HEADER = "deal_id stage amount_minor currency close_date".split()
CORNERS = ["previous_old", "previous_new", "current_old", "current_new"]
EFFECTS = ["movement_under_old", "definition_effect_current", "definition_effect_previous",
           "movement_under_new", "interaction"]
LIMIT = 100000


def need(ok, code):
    if not ok:
        raise ValueError(code)


def shape(row, keys):
    need(type(row) is dict and set(row) == set(keys.split()), "FIELDS")


def distinct(pairs):
    need(len(pairs) == len(dict(pairs)), "DUPLICATE_KEY")
    return dict(pairs)


def day(x):
    need(type(x) is str and re.fullmatch(r"\d{4}-\d\d-\d\d", x), "DATE")
    date.fromisoformat(x)
    return x


def stamp(x):
    need(type(x) is str and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", x), "UTC")
    datetime.fromisoformat(x)
    return x


def local(path, size):
    need(not path.is_symlink() and path.is_file(), "FILE")
    with path.open("rb") as f:
        data = f.read(size+1)
    need(len(data) <= size, "SIZE")
    return data.decode("utf-8-sig")


def stages(rows):
    need(type(rows) is list and 0 < len(rows) <= 64 and
         all(type(x) is str and re.fullmatch("[a-z][a-z0-9_-]{0,39}", x) for x in rows)
         and len(rows) == len(set(rows)), "STAGES")
    return set(rows)


def terms(folder, filtered):
    c = json.loads(local(folder / "case.json", 65536), object_pairs_hook=distinct)
    shape(c, "case_id synthetic currency minor_units_per_dollar close_date_inclusive snapshot_timezone "
             "known_stages rules inputs")
    need(c["case_id"] == VERSION and type(c["synthetic"]) is bool, "VERSION")
    need(c["currency"] == "USD" and type(c["minor_units_per_dollar"]) is int and
         c["minor_units_per_dollar"] == 100 and c["snapshot_timezone"] == "UTC", "UNITS")
    bounds = c["close_date_inclusive"]
    need(type(bounds) is list and len(bounds) == 2 and day(bounds[0]) <= day(bounds[1]), "PERIOD")
    known = stages(c["known_stages"])
    shape(c["rules"], "old new")
    for r in c["rules"].values():
        shape(r, "include")
        need(stages(r["include"]) <= known, "UNKNOWN_STAGE")
    need(set(c["rules"]["old"]["include"]) != set(c["rules"]["new"]["include"]), "UNCHANGED_RULE")
    files = c["inputs"]
    need(type(files) is dict and set(files) in ({"previous","current"},{"previous","current","invalid_previous"}),
         "SNAPSHOTS")
    need(not filtered or "invalid_previous" in files, "MISSING_NEGATIVE")
    for item in files.values():
        shape(item, "file as_of scope complete source_rows")
        need(type(item["file"]) is str and re.fullmatch("[a-zA-Z0-9_-]{1,80}[.]csv", item["file"]), "FILENAME")
        need(type(item["complete"]) is bool and type(item["scope"]) is str, "SCOPE")
        need(type(item["source_rows"]) is int and 0 < item["source_rows"] <= LIMIT, "ROW_COUNT")
        stamp(item["as_of"])
    a = files["invalid_previous" if filtered else "previous"]
    b = files["current"]
    need(a["as_of"] < b["as_of"] and a["file"].lower() != b["file"].lower(), "ORDER")
    return c, {"previous":a, "current":b}


def snapshot(folder, meta, known):
    stream = StringIO(local(folder / meta["file"], 16*1024*1024), newline="")
    it = csv.reader(stream, strict=True)
    need(next(it, None) == HEADER, "HEADER")
    rows = {}
    for row in it:
        need(len(row) == 5 and len(rows) < LIMIT, "COLUMNS_OR_LIMIT")
        key, stage, price, currency, closing = row
        need(re.fullmatch("[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}", key) and key not in rows, "DEAL_ID")
        need(stage in known and currency == "USD", "STAGE_OR_UNIT")
        need(re.fullmatch("0|[1-9][0-9]{0,9}", price), "AMOUNT")
        rows[key] = (stage, int(price), day(closing))
    return rows


def control(c, snapshots):
    con = sqlite3.connect(":memory:")
    try:
        con.execute("CREATE TABLE positions(period TEXT,deal TEXT,stage TEXT,cents INTEGER,closing TEXT,"
                    "PRIMARY KEY(period,deal)) STRICT")
        con.execute("CREATE TABLE definitions(basis TEXT,stage TEXT,included INTEGER,"
                    "PRIMARY KEY(basis,stage)) STRICT")
        con.executemany("INSERT INTO positions VALUES (?,?,?,?,?)",
                        ((k, key, *row) for k, rows in snapshots.items() for key, row in rows.items()))
        con.executemany("INSERT INTO definitions VALUES (?,?,?)",
                        ((basis, stage, int(stage in rule["include"])) for stage in c["known_stages"]
                         for basis, rule in c["rules"].items()))
        lo, hi = c["close_date_inclusive"]
        sql = (HOME / "control.sql").read_text("utf8")
        return con.execute(sql, dict(lo=lo,hi=hi)).fetchall()
    finally:
        con.close()


def trace(c, snapshots):
    lo, hi = c["close_date_inclusive"]
    def contribution(key, period, rule):
        stage, cents, close = snapshots[period][key]
        return cents if stage in c["rules"][rule]["include"] and lo <= close <= hi else 0
    entries = []
    for key in sorted(snapshots["previous"]):
        po, pn, co, cn = [contribution(key,p,r) for p in ("previous","current") for r in ("old","new")]
        entries.append((key,po,pn,co,cn,co-po,cn-co,pn-po,cn-pn,(cn-pn)-(co-po)))
    need(entries == control(c, snapshots), "SQL_MISMATCH")
    return [dict(zip(["deal_id",*CORNERS,*EFFECTS], row, strict=True)) for row in entries]


def fingerprint(data):
    return sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def audit(folder=HOME/"fixture", *, filtered=False):
    folder = Path(folder)
    c, meta = terms(folder, filtered)
    envelope = dict(schema="weekly-review/1",source=VERSION,synthetic=c["synthetic"],unit="USD-cent",
                    authority="none", as_of={k:item["as_of"] for k,item in meta.items()})
    def blocked(which):
        return {**envelope,"result":dict(status="BLOCKED", reason="INCOMPARABLE_EXPORT_SCOPE",
                repair=f"Re-export the {which} snapshot with all stages and the same population as the "
                       f"{'current' if which == 'previous' else 'previous'} snapshot.", decomposition=None)}
    for k, item in meta.items():
        if not item["complete"] or item["scope"] != "all_stages":
            return blocked(k)
    data = {k:snapshot(folder,item,c["known_stages"]) for k,item in meta.items()}
    for k, rows in data.items():
        if len(rows) != meta[k]["source_rows"]:
            return blocked(k)
    if set(data["previous"]) != set(data["current"]):
        result = blocked("previous")
        result["result"]["repair"] = (
            "Check both export rosters. For actual arrivals or exits, use cases.weekly.close with "
            "separate membership evidence. A missing row alone cannot prove a loss.")
        return result
    entries = trace(c, data)
    values = {k:sum(row[k] for row in entries) for k in CORNERS + EFFECTS}
    delta = values["current_new"] - values["previous_old"]
    primary = delta - values["movement_under_old"] - values["definition_effect_current"]
    alternate = delta - values["definition_effect_previous"] - values["movement_under_new"]
    need(primary == alternate == 0, "RESIDUAL")
    result = dict(status="REVIEW",reason="DEFINITION_CHANGED",**values, headline_change=delta,
                  primary_path_residual=primary, alternate_path_residual=alternate,
                  primary_path_details=[{k:r[k] for k in ("deal_id", *EFFECTS[:2])} for r in entries])
    return {**envelope,"result":result,"population":"paired-all-stages","rule_stages":
            {k:sorted(v["include"]) for k,v in c["rules"].items()}, "period":c["close_date_inclusive"],
            "rows":entries,"control":"sqlite-agrees","snapshot_hash":{k:fingerprint(v) for k,v in data.items()}}


def money(cents):
    dollars, rem = divmod(abs(cents), 100)
    return ("−" if cents < 0 else "") + f"${dollars:,}.{rem:02d}"


def note(report):
    r = report["result"]
    a, b = (report["as_of"][k][:10] for k in ("previous","current"))
    title = f"Weekly pipeline · {a} to {b} UTC" + (" · synthetic" if report["synthetic"] else "")
    if r["status"] == "BLOCKED":
        return f"{title}\n\nHold the comparison. {r['repair']}\nNo movement has been calculated."
    def m(k):
        return money(r[k])
    def rule(k):
        return ", ".join(report["rule_stages"][k])
    details = sorted(report["rows"], key=lambda x:(-abs(x["current_new"]-x["previous_old"]),x["deal_id"]))
    out = [title,"",f"The reported change was {m('headline_change')}. The stage rule changed.",
           f"Old rule ({rule('old')})   {m('previous_old')} → {m('current_old')}   {m('movement_under_old')}",
           f"New rule ({rule('new')})   {m('previous_new')} → {m('current_new')}   {m('movement_under_new')}",
           "",f"Move first under the old rule, then switch rules   {m('movement_under_old')} + {m('definition_effect_current')}",
           f"Switch first, then move under the new rule   {m('definition_effect_previous')} + {m('movement_under_new')}",
           f"The {m('interaction')} interaction is already in both paths. Never add it again.",
           "", "Largest contributions · old-rule movement, then current rule change"]
    for row in details[:8]:
        out.append(f"{row['deal_id']}   {money(row['movement_under_old'])}   {money(row['definition_effect_current'])}")
    out.extend(["",f"SQLite matched all {len(details):,} paired deals. Both paths have zero residual.",
                "Ask the reporting owner to choose a consistent basis before discussing growth.",
                "The changes do not identify a cause or predict the next period."])
    return "\n".join(out)
