"""Turn two read-only pipeline exports into a local finance brief and private owner queues."""
import argparse
import csv
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
from tempfile import TemporaryDirectory

HOME = Path(__file__).resolve().parent
sys.path.insert(0, str(HOME))

from cases.weekly.bridge import need
from cases.weekly.finance import finance
from cases.weekly.history import record, sign
from cases.weekly.intake import SIDES, controls, inspect, normalize, plan, roster_issues
from cases.weekly.movement import Incomplete, evidence, key, parse, verified
from cases.weekly.pack import preview, prior_book, private_pack, verify_pack
from cases.weekly.rehearsal import sample, templates


def outside(path):
    location = Path(os.path.abspath(path))
    need(not location.is_relative_to(HOME) and location == location.resolve()
         and not location.is_symlink(), "USE_PRIVATE_LOCAL_FOLDER")
    return location


def fresh(path):
    need(not path.exists() and not path.is_symlink(), "USE_FRESH_OUTPUT")
    return path


def book_path(folder):
    book = outside(folder.parent / "book.sqlite")
    need(not book.exists() or (book.is_file() and book.stat().st_nlink == 1), "DEDICATED_BOOK")
    for suffix in ("-wal", "-shm", "-journal"):
        side = outside(book.with_name(book.name + suffix))
        need(not side.exists() or (side.is_file() and side.stat().st_nlink == 1), "DEDICATED_BOOK")
    return book


def collect(args, folder):
    config = plan(outside(folder / "friday.json"))
    paths = {s: outside(getattr(args, s) or folder / (s + ".csv")) for s in SIDES}
    need(not os.path.samefile(*paths.values()), "TWO_EXPORT_FILES")
    data, records, stats, issues = inspect(paths, config)
    if issues:
        return 2, dict(state="INVALID", rows=stats, issues=issues, error="CHECK_RECORDS",
                       next="Repair all affected records or the map. Confirm both exports again.")
    ctl = controls(folder, data["policy"])
    if ctl is None:
        provisional = preview(data)
        summary = dict(state="EXPLORATORY", rows=stats, open=len(provisional["open"]),
                       next="No roster. Supply independent control files before review or sign-off.")
        if args.command == "run":
            target = fresh(folder / "preview")
            with TemporaryDirectory(dir=folder) as tmp:
                stage = Path(tmp) / "preview"
                finance(stage, data, provisional)
                stage.rename(fresh(target))
            summary["output"] = "preview/close.html"
        return 4, summary
    issues = roster_issues(ctl, records)
    if issues:
        return 4, dict(state="UNVERIFIED", rows=stats, issues=issues, error="ROSTER_MISMATCH",
                       next="Resolve each membership difference with the steward. Preserve both original files.")
    data["control"] = ctl
    with TemporaryDirectory(dir=folder) as tmp:
        stage = Path(tmp) / "result"
        stage.mkdir(mode=0o700)
        private = stage / "private"
        private.mkdir(mode=0o700)
        book = normalize(private / "cut", config, data)
        evidence(book)
        if args.command == "check":
            return 0, dict(state="CHECKED", rows=stats,
                           next="Both rosters match. Run the close to check history and reconcile movement.")
        target = fresh(folder / "review")
        db = book_path(folder)
        if config["policy"]["follows"]:
            verified(db.is_file(), "MISSING_PRIOR_EDITION")
        report = record(book, db, require_review=True)
        finance(stage / "finance", book, report)
        private_pack(private, config, book, records, stats, report, db)
        stage.rename(fresh(target))
        return result(report, stats, "review/finance/close.html")


def result(report, rows, output):
    return (3 if report["open"] else 0), dict(
        state=report["state"], edition=report["edition"], fingerprint=report["fingerprint"],
        signed=bool(report["signoff"]), replay=report.get("replay", False), rows=rows,
        open=len(report["open"]), resolved=len(report["resolved"]), output=output,
        next=("Check review/private/dispatch.csv and each outstanding item. " if report["open"] else "")
        + ("Local review recorded." if report["signoff"] else "Ask an independent reviewer to check the result."))


def review(args, folder):
    db = book_path(folder)
    verified(db.is_file(), "MISSING_BOOK")
    target = fresh(folder / "reviewed")
    source = outside(folder / "review" / "private" / "manifest.json")
    manifest = parse(source)
    verified(manifest["fingerprint"] == args.fingerprint, "CHECK_FINGERPRINT")
    edition = key(manifest["edition"])
    pair = prior_book(db, edition)
    verified(pair and pair[1]["fingerprint"] == args.fingerprint, "CHECK_EDITION")
    data, report = pair
    verify_pack(folder / "review", manifest, data, report)
    if report["signoff"]:
        verified(report["signoff"]["reviewer"] == args.reviewer and report["signoff"]["at"] == args.at
                 and (args.ack_open or not report["open"]), "ALREADY_SIGNED")
    else:
        report = sign(db, edition, args.reviewer, args.fingerprint, args.at, args.ack_open)
    with TemporaryDirectory(dir=folder) as tmp:
        stage = Path(tmp) / "reviewed"
        finance(stage, data, report)
        stage.rename(fresh(target))
    return result(report, manifest["rows"], "reviewed/close.html")


def perform(args):
    folder = outside(args.folder)
    need(folder.parent.is_dir() and folder.parent != folder, "PRIVATE_PARENT_FOLDER")
    if args.command in ("demo", "templates"):
        fresh(folder).mkdir(mode=0o700)
        if args.command == "demo":
            sample(folder)
            return 0, dict(state="STAGED", next="Run the fictional first folder, then inspect the hold.")
        templates(folder / "control")
        return 0, dict(state="STAGED", next="Have a steward fill the control CSVs. Map both exports in Start.html.")
    need(folder.is_dir(), "WEEK_FOLDER")
    if args.command == "sign":
        return review(args, folder)
    return collect(args, folder)


def run(args):
    try:
        return perform(args)
    except Incomplete as e:
        return 4, dict(state="UNVERIFIED", error=str(e),
                       next="Check cut times, page counts, independent membership, evidence and the last close.")
    except (OSError, sqlite3.Error) as e:
        return 5, dict(state="UNAVAILABLE", error=type(e).__name__,
                       next="Check private storage and paths. An identical retry can recover a recorded edition.")
    except (csv.Error, ValueError, KeyError, TypeError, RecursionError, OverflowError) as e:
        safe = str(e) if type(e) is ValueError and re.fullmatch("[A-Z][A-Z0-9_]{0,79}", str(e)) else "INPUT"
        return 2, dict(state="INVALID", error=safe,
                       next="Check the exported files, Friday plan and private output location.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="command", required=True)
    for command, help_text in (
        ("demo", "Prepare three fictional weeks in a new private book folder."),
        ("templates", "Make a blank control pack inside a new private week."),
        ("check", "Validate exports and coverage without appending a close."),
        ("run", "Write a new review, or a separate exploratory brief without controls."),
        ("sign", "Record an independent local review and render a new finance copy."),
    ):
        sub = actions.add_parser(command, help=help_text)
        sub.add_argument("folder", type=Path, help="Private book for demo, otherwise a private week folder")
        sub.add_argument("--json", action="store_true", help="Print a machine-readable result without source rows")
        if command in ("check", "run"):
            for side in SIDES:
                sub.add_argument("--" + side, type=Path, help="Read-only export, defaults to " + side + ".csv")
        if command == "sign":
            sub.add_argument("--reviewer", required=True, help="Independent reviewer key")
            sub.add_argument("--fingerprint", required=True, help="Exact reviewed edition fingerprint")
            sub.add_argument("--at", required=True, help="Review time in UTC, YYYY-MM-DDTHH:MM:SSZ")
            sub.add_argument("--ack-open", action="store_true", help="Explicitly acknowledge unresolved items")
    args = parser.parse_args()
    code, output = run(args)
    output.update(schema="friday-command/1", authority="none", external_actions=0)
    if args.json:
        print(json.dumps(output, indent=2))
    else:
        print(output["state"], output.get("error", ""), output.get("output", ""))
        for side, row in output.get("rows", {}).items():
            print(f'{side}: {row["accepted"]:,} accepted, {row["ambiguous"]:,} ambiguous, {row["rejected"]:,} rejected')
        for i in output.get("issues", [])[:12]:
            print(f'{i["cut"]} record {i["record"]} / {i["field"]} / {i["code"]}   {i["remedy"]}')
        if len(output.get("issues", [])) > 12:
            print("Add --json for all diagnostics.")
        if "open" in output:
            print(f'{output["open"]:,} outstanding')
        if "fingerprint" in output:
            print("Fingerprint", output["fingerprint"])
        print(output["next"])
    return code


if __name__ == "__main__":
    raise SystemExit(main())
