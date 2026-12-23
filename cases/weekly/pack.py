"""Separate an aggregate reading of the close from private deal and owner records."""
from collections import Counter, defaultdict
from contextlib import closing
from datetime import datetime
from hashlib import sha256
import sqlite3

from .history import load
from .intake import SIDES, write_csv, write_json
from .movement import checksum, movement, parse, verified


def prior_book(db_path, edition):
    with closing(sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        return load(db, edition)


def preview(data):
    """Uncontrolled inputs cannot create a ledger entry, a signed close or an assignment."""
    view = dict(data, control={"events": []})
    totals, trace, gaps = movement(view)
    return dict(state="EXPLORATORY", by_currency=totals, trace=trace, open=gaps, resolved=[],
                opening_queue=[], signoff=None, restatement_delta={}, prior_closing={})


def brief(data, result):
    p = data["policy"]
    controlled = result["state"] != "EXPLORATORY"
    currencies = {}
    for unit in sorted(result["by_currency"].keys() | result["prior_closing"].keys()
                       | {i["currency"] for i in result["open"]}):
        empty = dict.fromkeys("previous_old previous_new current_old current_new movement_old "
                              "definition_current movement_new definition_previous interaction headline residual".split(), 0)
        figures = result["by_currency"].get(unit, dict(**empty, flows={}))
        exclusions = {}
        for side, rule in zip(SIDES, ("old", "new"), strict=True):
            population = Counter()
            for stage, amount, currency, closes in data[side].values():
                if currency != unit:
                    continue
                if not p["start"] <= closes <= p["end"]:
                    group = "outside"
                elif stage in ("won", "lost"):
                    group = "closed"
                elif stage not in p[rule]:
                    group = "other_stage"
                else:
                    group = "included"
                population[group] += 1
                population[group + "_minor"] += amount
            exclusions[side] = dict(population)
        issues = [r for r in result["open"] if r["currency"] == unit]
        causes = Counter(r["reason"] for r in result["trace"] if r["currency"] == unit)
        currencies[unit] = dict(**figures, row_counts=dict(causes), population=exclusions,
                                open=len(issues), exposure_minor=sum(r["exposure_minor"] for r in issues),
                                overdue=sum(r.get("due", p["due"]) < p["current"] for r in issues),
                                prior_closing=result["prior_closing"].get(unit),
                                restatement_delta=result["restatement_delta"].get(unit))
    counts = {side: len(data[side]) for side in SIDES}
    pages = {s: data["control"][s]["pages_received"] for s in SIDES} if controlled else None
    return dict(schema="friday-finance/1", state=result["state"], synthetic=p["synthetic"],
                previous=p["previous"], current=p["current"], start=p["start"], end=p["end"],
                rule_changed=set(p["old"]) != set(p["new"]), old_stage_count=len(p["old"]),
                new_stage_count=len(p["new"]), rows=counts, pages=pages, unit="hundredths",
                independent_roster=controlled, correction=bool(p["restates"]) and controlled,
                signed_at=(result["signoff"] or {}).get("at"),
                brought_forward=len(result["opening_queue"]), resolved=len(result["resolved"]),
                open=len(result["open"]), by_currency=currencies, authority="none", external_actions=0)


def changed(data, result, db_path):
    if not result["restates"]:
        return []
    was, report = prior_book(db_path, result["restates"])

    def legs(rows):
        return {(x["deal"], x["currency"]): x for x in rows}

    old, new = legs(report["trace"]), legs(result["trace"])
    changes = []
    for deal, unit in sorted(old.keys() | new.keys()):
        a, b = old.get((deal, unit), {}), new.get((deal, unit), {})
        first, second = was["current"].get(deal), data["current"].get(deal)
        if a != b or first != second:
            changes.append([deal, unit, a.get("reason", "absent"), b.get("reason", "absent"),
                            a.get("current_new", 0), b.get("current_new", 0),
                            b.get("current_new", 0) - a.get("current_new", 0), a.get("proof"), b.get("proof")])
    for unit, amount in result["restatement_delta"].items():
        verified(sum(row[6] for row in changes if row[1] == unit) == amount, "CORRECTION_TOTAL")
    return changes


def queues(path, result):
    path.mkdir(mode=0o700)
    by_owner = defaultdict(list)
    present = {x["id"] for x in result["opening_queue"]}
    for row in result["open"]:
        age = datetime.fromisoformat(result["current"]) - datetime.fromisoformat(row["opened"])
        request = ("Find the prior key or a dated creation or entry record." if row["reason"] == "unexplained_in"
                   else "Check filters and transfers. Supply a dated exit record or the matching key.")
        by_owner[row["owner"]].append([
            row["id"], row["deal"], row["owner"], row["currency"], row["exposure_minor"],
            f'{row["exposure_minor"] // 100}.{row["exposure_minor"] % 100:02d}',
            row["reason"], row["opened"], age.days, row["due"],
            "late" if row["due"] < result["current"] else "due" if row["due"] == result["current"] else "pending",
            "carried" if row["id"] in present else "new", request,
        ])
    directory = []
    for number, (owner, entries) in enumerate(sorted(by_owner.items()), 1):
        filename = f"queue-{number:03d}.csv"
        write_csv(path / filename, "issue deal owner currency exposure_minor exposure reason opened age_days due "
                  "at_cut status evidence_request", entries)
        directory.append([owner, filename, len(entries)])
    return directory


def files(root):
    out = {}
    for item in root.rglob("*"):
        verified(item.resolve() == item and not item.is_symlink(), "CHECK_LOCAL_FILES")
        if item.is_file() and item != root / "private" / "manifest.json":
            with item.open("rb") as stream:
                digest = sha256()
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(chunk)
            out[item.relative_to(root).as_posix()] = digest.hexdigest()
    return out


def verify_pack(root, manifest, data, report):
    # Detect local edits before recording a review. The ledger still supplies the comparison.
    verified("files" in manifest and files(root) == manifest["files"], "REVIEW_FILES_CHANGED")
    actual = parse(root / "finance" / "bridge.json")
    verified(type(actual) is dict, "CHECK_FINANCE_COPY")
    expected = brief(data, report if actual.get("signed_at") else dict(report, signoff=None))
    verified(actual == expected, "CHECK_FINANCE_COPY")


def private_pack(folder, config, data, records, stats, report, db_path):
    """The map, raw join keys, correction details and dispatch list stay with the operator."""
    write_json(folder / "friday.json", config)
    write_json(folder / "receipt.json", report)
    index = queues(folder.parent / "sellers", report)
    write_csv(folder / "dispatch.csv", "owner file open", index)
    def details(deal):
        for side in SIDES:
            yield from data[side].get(deal, [None] * 4)

    write_csv(folder / "trace.csv", "deal previous_record current_record currency reason proof "
              "previous_old previous_new current_old current_new movement definition reported "
              "prior_stage prior_amount_minor prior_unit prior_date stage amount_minor unit close_date",
              ([x["deal"], *(records[s].get(x["deal"]) for s in SIDES), x["currency"], x["reason"],
                x["proof"], x["previous_old"], x["previous_new"], x["current_old"], x["current_new"],
                x["movement"], x["definition"], x["reported"], *details(x["deal"])] for x in report["trace"]))
    changes = changed(data, report, db_path)
    write_csv(folder / "corrections.csv", "deal currency was now prior_close revised_close delta old_proof new_proof",
              changes)
    opening = {r["id"]: r for r in report["opening_queue"]}
    changeset = sorted((row["id"], row["deal"], opening.get(row["id"], {}).get("owner"), row["owner"],
                        row["decisions"][-1]["action"], row["decisions"][-1]["proof"])
                       for row in report["open"] + report["resolved"]
                       if row["decisions"] and row["decisions"][-1]["edition"] == report["edition"])
    write_csv(folder / "decisions.csv", "issue deal prior_owner owner decision proof", changeset)
    write_json(folder / "manifest.json", dict(schema="friday-run/1", edition=report["edition"],
               state=report["state"], replay=report["replay"], snapshots=config["snapshots"],
               files=files(folder.parent), policy_digest=checksum(data["policy"]), control_digest=checksum(data["control"]),
               imported=report["imported"], input_digest=report["input_digest"], fingerprint=report["fingerprint"],
               rows=stats, join=["deal", "currency"], changed_legs=len(changes), decisions=len(changeset),
               open=len(report["open"]), resolved=len(report["resolved"]), queues=len(index),
               authority="none", external_actions=0))
