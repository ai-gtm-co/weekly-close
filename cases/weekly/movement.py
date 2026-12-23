"""Explain ordinary membership changes, then bridge two definitions without mixing currencies."""
from __future__ import annotations

from collections import Counter, defaultdict
from contextlib import closing
import csv
from hashlib import sha256
from io import StringIO
import json
import re
import sqlite3

from .bridge import LIMIT, day, distinct, local, need, shape, stamp


class Incomplete(ValueError):
    """No population, no comparison. A known change in membership is different."""


def verified(condition, code):
    if not condition:
        raise Incomplete(code)


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)


def checksum(obj):
    return sha256(encode(obj).encode()).hexdigest()


def key(value):
    need(type(value) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", value), "USE_OPAQUE_KEYS")
    return value


def keys(value):
    need(type(value) is list and len(value) <= LIMIT and all(key(k) for k in value)
         and len(value) == len(set(value)), "UNIQUE_IDS")
    return set(value)


def parse(path):
    return json.loads(local(path, 16 * 1024**2), object_pairs_hook=distinct)


def check_policy(policy):
    shape(policy, "schema scope edition follows restates reason previous current start end "
                  "owner due source revision stages old new synthetic")
    need(policy["schema"] == "weekly-cut/2" and type(policy["synthetic"]) is bool, "VERSION")
    for field in ("scope", "edition", "owner", "source", "revision"):
        key(policy[field])
    for field in ("follows", "restates", "reason"):
        if policy[field] is not None:
            key(policy[field])
    need(bool(policy["restates"]) == bool(policy["reason"]), "RESTATEMENT_REASON")
    need(stamp(policy["previous"]) < stamp(policy["current"]) <= stamp(policy["due"]), "CLOCK")
    need(day(policy["start"]) <= day(policy["end"]), "WINDOW")
    stages = keys(policy["stages"])
    for rule in ("old", "new"):
        include = keys(policy[rule])
        need(include and include <= stages and not include.intersection({"won", "lost"}), "RULE")
    return stages


def read_week(folder, expected=None):
    policy = parse(folder / "policy.json")
    stages = check_policy(policy)
    control = parse(folder / "control.json")
    shape(control, "schema scope edition steward previous current events decisions")
    need(control["schema"] == "close-control/1", "CONTROL_VERSION")
    verified(key(control["steward"]) not in (policy["source"], policy["owner"])
             and control["scope"] == policy["scope"] and control["edition"] == policy["edition"],
             "CHECK_STEWARD_AND_SCOPE")
    snapshots = {}
    for side in ("previous", "current"):
        meta = control[side]
        shape(meta, "at ids complete pages_expected pages_received")
        verified(meta["at"] == policy[side] and meta["complete"] is True
                 and type(meta["pages_expected"]) is type(meta["pages_received"]) is int
                 and 0 < meta["pages_expected"] == meta["pages_received"], "INCOMPLETE_" + side.upper())
        roster = keys(meta["ids"])
        raw = StringIO(local(folder / (side + ".csv"), 32 * 1024**2), newline="")
        stream = csv.reader(raw, strict=True)
        need(next(stream, []) == ["deal_id", "stage", "amount_minor", "currency", "close_date"], "HEADER")
        rows = {}
        for number, data in enumerate(stream, 2):
            pos = side + "_ROW_" + str(number) + "_"
            need(len(data) == 5 and len(rows) < LIMIT, pos + "COLUMNS_OR_LIMIT")
            deal, stage, amount, unit, closes = data
            need(key(deal) not in rows, pos + "DUPLICATE")
            need(stage in stages, pos + "UNMAPPED_STAGE")
            need(unit in ("USD", "EUR", "CAD", "GBP"), pos + "CURRENCY")
            need(re.fullmatch(r"0|[1-9][0-9]{0,9}", amount), pos + "AMOUNT_MINOR")
            rows[deal] = [stage, int(amount), unit, day(closes)]
        verified(set(rows) == roster, "ROSTER_MISMATCH_" + side.upper())
        snapshots[side] = rows
    need(type(control["events"]) is list and type(control["decisions"]) is list, "CONTROL_ROWS")
    book = dict(policy=policy, control=control, **snapshots)
    owners = folder / "assignments.json"
    if owners.exists() or owners.is_symlink():
        mapping = parse(owners)
        need(type(mapping) is dict and mapping.keys() <= (book["previous"].keys() | book["current"].keys())
             and all(key(v) for v in mapping.values()), "ASSIGNMENTS")
        book["assignments"] = mapping
    path = folder / "handoff.json"
    if path.exists() or expected is not None:
        verified(path.is_file() and not path.is_symlink(), "MISSING_BRIDGE")
        handoff = parse(path)
        verified(type(handoff) is dict and handoff.get("schema") == "bridge-handoff/1" and handoff.get("authority") == "none"
                 and handoff.get("unit", "hundredths") == "hundredths"
                 and handoff.get("external_actions") == 0 and handoff.get("scope") == policy["scope"]
                 and handoff.get("edition") == policy["edition"] and handoff.get("normalized_digest") == checksum(book)
                 and (expected is None or expected == checksum(book)), "CHANGED_BRIDGE_INPUT")
        verified(type(handoff.get("map_digest")) is str and re.fullmatch("[a-f0-9]{64}", handoff["map_digest"]),
                 "CHECK_MAP_EDITION")
        book["imported"] = dict(map_revision=key(handoff["map_revision"]),
                                map_digest=handoff["map_digest"], normalized_digest=checksum(book))
        if "source_digests" in handoff:
            digests = handoff["source_digests"]
            shape(digests, "previous current")
            need(all(re.fullmatch("[a-f0-9]{64}", v) for v in digests.values()), "SOURCE_DIGEST")
            book["imported"]["source_digests"] = digests
    return book


def evidence(book):
    rules = book["policy"]
    events = {}
    for event in book["control"]["events"]:
        shape(event, "deal kind effective proof")
        deal = key(event["deal"])
        a, b = deal in book["previous"], deal in book["current"]
        need(a != b and deal not in events, "UNRELATED_OR_DUPLICATE_EVIDENCE")
        need(event["kind"] in (("exited", "scope_out") if a else ("created", "scope_in")), "WRONG_DIRECTION")
        need(rules["previous"] < stamp(event["effective"]) <= rules["current"], "EVENT_TIME")
        key(event["proof"])
        events[deal] = event
    return events


def independent(book):
    """SQL prices each observed row alone, before any membership or definition join."""
    p = book["policy"]
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript("""
          CREATE TABLE fact(side TEXT,deal TEXT,stage TEXT,n INTEGER,unit TEXT,closes TEXT,
                            PRIMARY KEY(side,deal)) STRICT;
          CREATE TABLE rule(stage TEXT PRIMARY KEY,old INTEGER,new INTEGER) STRICT;
        """)
        db.executemany("INSERT INTO rule VALUES(?,?,?)", (
            (stage, int(stage in p["old"]), int(stage in p["new"])) for stage in p["stages"]))
        db.executemany("INSERT INTO fact VALUES(?,?,?,?,?,?)",
                       ((side, deal, *row) for side in ("previous", "current")
                        for deal, row in book[side].items()))
        return {(d, u): [a, b, c, e] for d, u, a, b, c, e in db.execute("""
          SELECT deal,unit,
            SUM(n*old*(side='previous')*(closes BETWEEN :lo AND :hi)),
            SUM(n*new*(side='previous')*(closes BETWEEN :lo AND :hi)),
            SUM(n*old*(side='current')*(closes BETWEEN :lo AND :hi)),
            SUM(n*new*(side='current')*(closes BETWEEN :lo AND :hi))
          FROM fact JOIN rule USING(stage) GROUP BY deal,unit""", dict(lo=p["start"], hi=p["end"]))}


def movement(book):
    """Account for each leg at most once. Definition effects are measured on the final book."""
    p, a, b = book["policy"], book["previous"], book["current"]
    events, check = evidence(book), independent(book)
    totals, flows = defaultdict(Counter), defaultdict(Counter)
    trace, pending = [], []
    old, new = set(p["old"]), set(p["new"])

    def cell(row, unit, rule):
        return row[1] if (row and row[2] == unit and row[0] in rule
                          and p["start"] <= row[3] <= p["end"]) else 0

    for deal in sorted(a.keys() | b.keys()):
        before, after = a.get(deal), b.get(deal)
        for unit in sorted({row[2] for row in (before, after) if row}):
            po, pn, co, cn = [cell(row, unit, rule) for row in (before, after) for rule in (old, new)]
            need(check.pop((deal, unit)) == [po, pn, co, cn], "CONTROL_TOTAL")
            proof = events.get(deal, {})
            if not before or not after:
                reason = proof.get("kind", "unexplained_out" if before else "unexplained_in")
            elif before[2] != after[2]:
                reason = "currency_out" if before[2] == unit else "currency_in"
            elif before[0] in old and after[0] in ("won", "lost"):
                reason = after[0]
            elif before[0] in ("won", "lost") and after[0] in old:
                reason = "reopened"
            elif p["start"] <= before[3] <= p["end"] < after[3]:
                reason = "slipped_later"
            elif p["start"] <= after[3] <= p["end"] < before[3]:
                reason = "pulled_in"
            elif after[3] < p["start"] <= before[3] <= p["end"]:
                reason = "moved_before_window"
            elif before[3] < p["start"] <= after[3] <= p["end"]:
                reason = "entered_from_earlier"
            elif before[0] != after[0]:
                reason = "reclassified"
            else:
                reason = "resized" if before[1] != after[1] else "retained"
            if reason.startswith("unexplained"):
                pending.append(dict(deal=deal, reason=reason, currency=unit,
                                    exposure_minor=max(po, pn, co, cn)))
            values = dict(previous_old=po, previous_new=pn, current_old=co, current_new=cn)
            totals[unit].update(values)
            flows[unit][reason] += co-po
            trace.append(dict(deal=deal, currency=unit, reason=reason, proof=proof.get("proof"),
                              **values, movement=co-po, definition=cn-co, reported=cn-po))
    need(not check, "CONTROL_POPULATION")
    summary = {}
    for unit, v in sorted(totals.items()):
        po, pn, co, cn = (v[k] for k in ("previous_old", "previous_new", "current_old", "current_new"))
        residual = cn - po - sum(flows[unit].values()) - (cn-co)
        need(residual == 0 and cn-po == (pn-po)+(cn-pn), "RESIDUAL")
        summary[unit] = dict(**v, flows=dict(sorted(flows[unit].items())), movement_old=co-po,
                             definition_current=cn-co, movement_new=cn-pn, definition_previous=pn-po,
                             interaction=(cn-pn)-(co-po), headline=cn-po, residual=residual)
    return summary, trace, pending
