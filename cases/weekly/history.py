"""An append-only local close with explicit predecessor, sign-off and restatement records."""
from __future__ import annotations

from contextlib import closing
import json
import sqlite3

from .bridge import need, shape, stamp
from .movement import checksum, encode, key, movement, verified


SQL = """
CREATE TABLE IF NOT EXISTS edition(
  seq INTEGER PRIMARY KEY, id TEXT UNIQUE NOT NULL, digest TEXT NOT NULL, inputs TEXT NOT NULL,
  receipt TEXT NOT NULL, fingerprint TEXT NOT NULL
) STRICT;
CREATE TABLE IF NOT EXISTS signoff(
  id TEXT PRIMARY KEY REFERENCES edition(id), reviewer TEXT NOT NULL, signed_at TEXT NOT NULL,
  fingerprint TEXT NOT NULL, acknowledged INTEGER NOT NULL
) STRICT;
CREATE VIEW IF NOT EXISTS latest_close AS
 SELECT e.id,e.seq,json_extract(e.receipt,'$.state') AS state,e.fingerprint,s.reviewer,s.signed_at
 FROM edition e LEFT JOIN signoff s USING(id) WHERE e.seq=(SELECT MAX(seq) FROM edition);
CREATE VIEW IF NOT EXISTS weekly_balance AS
 SELECT e.id AS edition, unit.key AS currency,
 json_extract(unit.value,'$.previous_old') AS prior_minor,
 json_extract(unit.value,'$.movement_old') AS movement_minor,
 json_extract(unit.value,'$.definition_current') AS definition_minor,
 json_extract(unit.value,'$.current_new') AS closing_minor,
 json_extract(unit.value,'$.residual') AS residual_minor
 FROM edition e, json_each(e.receipt,'$.by_currency') unit;
CREATE VIEW IF NOT EXISTS movement_legs AS
 SELECT e.id AS edition,json_extract(leg.value,'$.deal') AS deal,json_extract(leg.value,'$.currency') AS currency,
 json_extract(leg.value,'$.reason') AS reason,json_extract(leg.value,'$.movement') AS movement_minor,
 json_extract(leg.value,'$.definition') AS definition_minor,json_extract(leg.value,'$.proof') AS evidence
 FROM edition e, json_each(e.receipt,'$.trace') leg;
CREATE VIEW IF NOT EXISTS outstanding AS
 SELECT e.id AS edition,json_extract(x.value,'$.id') AS issue,json_extract(x.value,'$.deal') AS deal,
 json_extract(x.value,'$.owner') AS owner,json_extract(x.value,'$.due') AS due,
 json_extract(x.value,'$.currency') AS currency,json_extract(x.value,'$.exposure_minor') AS exposure_minor,
 json_extract(x.value,'$.reason') AS reason,json_extract(x.value,'$.revision') AS source_revision
 FROM edition e, json_each(e.receipt,'$.open') x WHERE e.seq=(SELECT MAX(seq) FROM edition);
CREATE VIEW IF NOT EXISTS signed_editions AS
 SELECT id,reviewer,signed_at,acknowledged,fingerprint FROM signoff;
"""
for table in ("edition", "signoff"):
    for op in ("update", "delete"):
        SQL += (f"CREATE TRIGGER IF NOT EXISTS preserve_{table}_{op} BEFORE {op} ON {table} "
                "BEGIN SELECT RAISE(ABORT,'append a new edition'); END;\n")


def load(db, edition=None):
    if edition is None:
        row = db.execute("SELECT * FROM edition ORDER BY seq DESC LIMIT 1").fetchone()
    else:
        row = db.execute("SELECT * FROM edition WHERE id=?", (edition,)).fetchone()
    if not row:
        return None
    _, label, original, raw, body, fingerprint = row
    data, report = json.loads(raw), json.loads(body)
    need(original == checksum(data) == report["input_digest"] and checksum(report) == fingerprint
         and report["edition"] == data["policy"]["edition"] == label, "EDITION_DAMAGED")
    signature = db.execute("SELECT reviewer,signed_at,fingerprint,acknowledged FROM signoff WHERE id=?",
                           (label,)).fetchone()
    need(not signature or signature[2] == fingerprint, "SIGNOFF_MISMATCH")
    signed = dict(reviewer=signature[0], at=signature[1], acknowledged=signature[3]) if signature else None
    return data, dict(**report, fingerprint=fingerprint, signoff=signed)


def read(path, edition=None):
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        data = load(db, edition)
        need(data, "UNKNOWN_EDITION")
        return data[1]


def sign(path, edition, reviewer, fingerprint, at, ack):
    """The host supplies a verified reviewer. Local sign-off never authorizes external action."""
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=rw", uri=True, isolation_level=None)) as db:
        db.execute("BEGIN IMMEDIATE")
        previous = load(db)
        need(previous and previous[1]["edition"] == edition, "REVIEW_LATEST")
        policy, report = previous[0]["policy"], previous[1]
        need(not report["signoff"] and report["fingerprint"] == fingerprint, "CHECK_EDITION")
        need(key(reviewer) not in (policy["owner"], policy["source"]) and stamp(at) >= policy["current"],
             "INDEPENDENT_SIGNOFF")
        need(all(reviewer != item["owner"] for item in report["open"]), "INDEPENDENT_SIGNOFF")
        need(ack or not report["open"], "ACKNOWLEDGE_OPEN_ITEMS")
        db.execute("INSERT INTO signoff VALUES(?,?,?,?,?)",
                   (edition, reviewer, at, fingerprint, len(report["open"])))
        checked = load(db, edition)[1]
        db.commit()
        return checked


def roll(book, last):
    p = book["policy"]
    if not last:
        need(p["follows"] is None and p["restates"] is None, "MISSING_PRIOR_EDITION")
        return {}, {}
    prior, report = last
    prev = prior["policy"]
    verified(p["follows"] == prev["edition"], "USE_LATEST_EDITION")
    verified(all(p[k] == prev[k] for k in ("scope", "source", "synthetic", "start", "end")),
             "DIFFERENT_BOOK_OR_WINDOW")
    if p["restates"]:
        verified(p["restates"] == prev["edition"] and p["previous"] == prev["previous"] and
                 p["current"] == prev["current"] and p["revision"] != prev["revision"] and
                 book["previous"] == prior["previous"] and set(p["old"]) == set(prev["old"]),
                 "CHECK_RESTATEMENT_BASE")
        balances = {c: v["current_new"] for c, v in report["by_currency"].items()}
    else:
        verified(p["previous"] == prev["current"] and book["previous"] == prior["current"]
                 and set(p["old"]) == set(prev["new"]), "PRIOR_CUT_DRIFT_USE_RESTATEMENT")
        balances = {}
    return {row["id"]: row for row in report["open"]}, balances


def carry(book, previous, pending):
    p, ctl = book["policy"], book["control"]
    outstanding, resolved, changed = dict(previous), [], set()
    for decision in ctl["decisions"]:
        shape(decision, "issue action reviewer owner proof")
        issue = key(decision["issue"])
        verified(issue in previous and issue not in changed, "UNKNOWN_OR_REPEATED_ISSUE")
        changed.add(issue)
        row = previous[issue]
        require_owner = key(decision["reviewer"])
        verified(require_owner in (row["owner"], ctl["steward"]), "CHECK_CURRENT_OWNER")
        key(decision["proof"])
        key(decision["owner"])
        action = decision["action"]
        need(action in ("transfer", "decline", "resolve"), "DECISION")
        need((action == "transfer") == (decision["owner"] != row["owner"]), "TRANSFER_OWNER")
        update = dict(row, owner=decision["owner"], decisions=[*row["decisions"],
                      dict(decision, edition=p["edition"])])
        if action == "resolve":
            verified(require_owner == ctl["steward"], "STEWARD_PROOF_REQUIRED")
            resolved.append(update)
            del outstanding[issue]
        else:
            outstanding[issue] = update
    for item in pending:
        # Restating the same economic event must not produce two tickets for one gap.
        identity = [p["scope"], p["current"], item["deal"], item["reason"]]
        issue = "gap-" + checksum(identity)[:16]
        if issue in outstanding:
            outstanding[issue] = dict(outstanding[issue], **item)
        else:
            verified(issue not in changed, "UNRESOLVED_RESTATEMENT")
            owner = book.get("assignments", {}).get(item["deal"], p["owner"])
            outstanding[issue] = dict(item, id=issue, owner=owner, due=p["due"],
                                      opened=p["current"], revision=p["revision"], decisions=[])
    return sorted(outstanding.values(), key=lambda row: (row["due"], row["id"])), resolved


def record(book, path, *, require_review=False):
    p = book["policy"]
    summary, trace, pending = movement(book)
    identity = checksum(book)
    with closing(sqlite3.connect(path, timeout=15, isolation_level=None)) as db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA synchronous=FULL")
        tables = {x[0] for x in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        need(tables in (set(), {"edition", "signoff"}), "USE_DEDICATED_CLOSE_DATABASE")
        db.executescript(SQL)
        db.execute("BEGIN IMMEDIATE")
        existing = load(db, p["edition"])
        if existing:
            verified(existing[1]["input_digest"] == identity, "EDITION_ALREADY_EXISTS")
            db.rollback()
            return dict(existing[1], replay=True)
        last = load(db)
        previous, balances = roll(book, last)
        if last and require_review:
            verified(last[1]["signoff"] or p["restates"], "REVIEW_PREVIOUS_CLOSE")
            old_map = last[1].get("imported")
            new_map = book.get("imported")
            if old_map and new_map and old_map["map_revision"] == new_map["map_revision"]:
                verified(old_map["map_digest"] == new_map["map_digest"], "REVISE_CHANGED_MAP")
        items, resolved = carry(book, previous, pending)
        restated = {c: summary.get(c, {}).get("current_new", 0) - balances.get(c, 0)
                    for c in sorted(set(summary) | balances.keys())} if p["restates"] else {}
        report = dict(schema="weekly-close/2", edition=p["edition"], scope=p["scope"],
                      synthetic=p["synthetic"], authority="none", external_actions=0,
                      state="HOLD" if items else "REVIEW", owner=p["owner"],
                      previous=p["previous"], current=p["current"], revision=p["revision"],
                      prior=p["follows"], prior_signature=last[1]["signoff"] if last else None,
                      old=p["old"], new=p["new"], restates=p["restates"], reason=p["reason"],
                      restatement_delta=restated, prior_closing=balances,
                      imported=book.get("imported"), by_currency=summary, trace=trace, open=items, resolved=resolved,
                      opening_queue=list(previous.values()), input_digest=identity, sql="AGREES")
        db.execute("INSERT INTO edition(id,digest,inputs,receipt,fingerprint) VALUES (?,?,?,?,?)",
                   (p["edition"], identity, encode(book), encode(report), checksum(report)))
        output = load(db, p["edition"])[1]
        db.commit()
        return dict(output, replay=False)
