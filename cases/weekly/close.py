"""Reconcile a weekly pipeline cut, explain changes and carry open decisions forward."""
import argparse
import csv
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from .history import read, record, sign
from .movement import Incomplete, read_week


def amount(value):
    n, c = divmod(abs(value), 100)
    return ("-" if value < 0 else "+" if value > 0 else "") + f"{n:,}.{c:02d}"


def note(report):
    if "error" in report:
        return f"{report['state']}  {report['error']}\n{report['next']}"
    output = [
        f"{report['edition']}  |  {report['state']}  |  {report['current'][:10]} UTC"
        + ("  |  fictional data" if report["synthetic"] else ""),
        f"Previously included {', '.join(report['old'])}. Now including {', '.join(report['new'])}.",
    ]
    for unit, row in report["by_currency"].items():
        output.extend(["", f"{unit}    Reported {amount(row['headline'])}",
                       f"   Same rule {amount(row['movement_old'])}    Definition {amount(row['definition_current'])}",
                       f"   Using the new rule in both weeks {amount(row['movement_new'])}",
                       "   " + "   ".join(f"{reason} {amount(n)}" for reason, n in row["flows"].items() if n)])
    if report["restates"]:
        output.append(f"Restates {report['restates']} for {report['reason']}.")
        output.extend(f"   {c}  {amount(n)} vs that edition." for c, n in report["restatement_delta"].items())
    output.extend(["", f"{len(report['opening_queue'])} brought forward, {len(report['resolved'])} resolved, "
                       f"{len(report['open'])} open."])
    for issue in report["open"][:10]:
        output.append(f"   {issue['deal']}  {issue['currency']} {amount(issue['exposure_minor']).lstrip('+')}"
                      f"  {issue['reason']}  {issue['owner']}  due {issue['due']}  {issue['id']}")
    if report["open"]:
        output.append("Use --json for the full queue, original assignments and evidence.")
    output.append("Check the unresolved records before explaining movement." if report["open"]
                  else "Ask the reporting owner to review the comparable series.")
    output.append("Signed locally by " + report["signoff"]["reviewer"] if report["signoff"]
                  else "Awaiting sign-off. No external action.")
    return "\n".join(line.rstrip() for line in output if line != "   ")


def example(path):
    source = Path(__file__).resolve().parent / "weeks"
    first = record(read_week(source / "first"), path)
    sign(path, first["edition"], "finance", first["fingerprint"], "2026-11-14T09:00:00Z", True)
    second = record(read_week(source / "second"), path)
    sign(path, second["edition"], "finance", second["fingerprint"], "2026-11-21T09:00:00Z", True)
    corrected = record(read_week(source / "correction"), path)
    return [read(path, first["edition"]), read(path, second["edition"]), corrected]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    action = p.add_mutually_exclusive_group(required=True)
    action.add_argument("--folder", type=Path)
    action.add_argument("--show", metavar="EDITION", help="Use latest for the most recent edition")
    action.add_argument("--sign", metavar="EDITION")
    action.add_argument("--demo", action="store_true")
    p.add_argument("--db", type=Path, help="Dedicated local SQLite file for this book and reporting window")
    p.add_argument("--expected", help="Independently retained normalized_digest from Skills")
    p.add_argument("--reviewer")
    p.add_argument("--fingerprint")
    p.add_argument("--at", help="UTC sign-off time")
    p.add_argument("--ack-open", action="store_true", help="Acknowledge the unresolved queue at sign-off")
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    if bool(args.db) == args.demo:
        p.error("Use --db with --folder, --show or --sign. The demo uses disposable storage.")
    if args.expected and not args.folder:
        p.error("Use --expected only with an imported folder.")
    if args.sign and not all((args.at, args.fingerprint, args.reviewer)):
        p.error("A sign-off requires --reviewer, --fingerprint and --at.")
    try:
        if args.demo:
            with TemporaryDirectory() as tmp:
                reports = example(Path(tmp) / "close.sqlite")
            print(json.dumps(reports, indent=2) if args.json else "\n\n".join(map(note, reports)))
            return 0
        if args.show:
            result = read(args.db, None if args.show == "latest" else args.show)
        elif args.sign:
            result = sign(args.db, args.sign, args.reviewer, args.fingerprint, args.at, args.ack_open)
        else:
            result = record(read_week(args.folder, args.expected), args.db)
        code = 3 if result["state"] == "HOLD" else 0
    except Incomplete as err:
        result = dict(state="UNVERIFIED", error=str(err), next="Check the independent roster, evidence and previous edition.",
                      external_actions=0)
        code = 4
    except (sqlite3.Error, OSError) as err:
        result = dict(state="UNAVAILABLE", error=type(err).__name__, next="Check file access and the database path.")
        code = 5
    except (ValueError, KeyError, TypeError, OverflowError, RecursionError, csv.Error) as err:
        safe = str(err) if type(err) is ValueError and str(err).isascii() and str(err).replace("_", "").isalnum() else "INPUT"
        result = dict(state="INVALID", error=safe, next="Check the field names, units, evidence and code lists.")
        code = 2
    print(json.dumps(result, indent=2) if args.json else note(result))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
