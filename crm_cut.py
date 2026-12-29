"""Compare a controlled weekly cut with a pinned three-CRM reconciliation offline."""
import argparse
from collections import Counter
import csv
import json
import os
from pathlib import Path
import re
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cases.weekly.bridge import distinct, local, need, shape, stamp
from cases.weekly.history import record
from cases.weekly.movement import Incomplete, checksum, read_week, verified

# Version and mapping digest from the three-CRM export profiles.
PROFILES = {
    "salesforce": ("salesforce-opportunity/1", "2dac543011f1ec19acd1f7d48ecdaf05a07a18b87ee690ba7cacb4bfd44e6819"),
    "hubspot": ("hubspot-deal/1", "32405dcd961461af32620d9978a11a7b3d926fbbc52e1a6fde905378af1fdd4b"),
    "zoho": ("zoho-deal/1", "9e03e6317da099c9d23285311d8b38ed648189be522d8702c5a4bbe24299bddc"),
}


def digest(value):
    need(type(value) is str and re.fullmatch("[0-9a-f]{64}", value), "DIGEST")
    return value


def check_sources(sources, population, population_hash):
    verified(type(sources) is dict and sources.keys() == PROFILES.keys(), "SOURCE_SET")
    for name, profile in PROFILES.items():
        source = sources[name]
        shape(source, "profile mapping_sha256 source_sha256 page_sha256 positions population_sha256")
        verified((source["profile"], source["mapping_sha256"]) == profile, "SOURCE_PROFILE")
        verified(source["population_sha256"] == population_hash, "SOURCE_POPULATION")
        digest(source["source_sha256"])
        pages, positions = source["page_sha256"], source["positions"]
        need(type(pages) is list and 1 <= len(pages) <= 1000, "PAGES")
        for page in pages:
            digest(page)
        verified(type(positions) is dict and positions.keys() == population.keys(), "SOURCE_ROSTER")
        rows = [set() for _ in pages]
        for pointer in positions.values():
            shape(pointer, "page row sha256")
            digest(pointer["sha256"])
            page, row = pointer["page"], pointer["row"]
            need(type(page) is int and 1 <= page <= len(pages) and type(row) is int
                 and row > 0 and row not in rows[page - 1], "POSITION")
            rows[page - 1].add(row)
        verified(all(group and max(group) == len(group) for group in rows), "SOURCE_GAP")


def compare(book, report, expect):
    shape(report, "schema state certified authority external_actions control_sha256 scope as_of "
                  "known_at active deleted population population_sha256 evidence sha256")
    verified(report["sha256"] == digest(expect) == checksum({k: v for k, v in report.items() if k != "sha256"}),
             "REPORT_CHANGED")
    need(report["schema"] == "deal-reconciliation/2", "VERSION")
    verified(report["state"] == "REVIEW" and report["certified"] is True and report["authority"] == "none"
             and type(report["external_actions"]) is int and report["external_actions"] == 0, "REVIEW_ONLY")
    digest(report["control_sha256"])
    policy = book["policy"]
    scope = checksum(["commercial", policy["scope"]])
    verified(len(policy["scope"]) <= 64 and report["scope"] == scope, "SCOPE")
    verified(policy["current"] == stamp(report["as_of"]) <= stamp(report["known_at"]), "CUT_CLOCK")
    population = report["population"]
    need(type(population) is dict and 1 <= len(population) <= 10000, "POPULATION")
    verified(checksum(population) == report["population_sha256"], "POPULATION_CHANGED")
    check_sources(report["evidence"], population, report["population_sha256"])

    current = {}
    for deal, (_, amount, currency, _) in book["current"].items():
        ref = "deal-" + checksum([scope, "deal", deal])[:24]
        verified(len(deal) <= 64 and ref not in current, "DEAL_KEY")
        current[ref] = (amount, currency)
    active = {}
    for ref, fact in population.items():
        need(re.fullmatch("deal-[0-9a-f]{24}", ref) and type(fact["deleted"]) is bool, "DEAL")
        fields = "deleted effective_at observed_at"
        shape(fact, fields if fact["deleted"] else fields + " amount_minor currency deal_owner")
        effective, observed = stamp(fact["effective_at"]), stamp(fact["observed_at"])
        verified(effective <= report["as_of"] and effective <= observed <= report["known_at"], "FACT_CLOCK")
        if fact["deleted"]:
            verified(ref not in current, "TOMBSTONE_PRESENT")
        else:
            need(re.fullmatch("seller-[0-9a-f]{24}", fact["deal_owner"])
                 and type(fact["amount_minor"]) is int, "ACTIVE_DEAL")
            active[ref] = (fact["amount_minor"], fact["currency"])
    verified(type(report["active"]) is type(report["deleted"]) is int and report["active"] == len(active)
             and report["deleted"] == len(population) - len(active), "COUNTS")
    verified(current.keys() == active.keys(), "ACTIVE_ROSTER")
    verified(current == active, "AMOUNT_OR_CURRENCY")


def review(folder, path, expect, expect_week=None):
    folder, path = Path(os.path.abspath(folder)), Path(os.path.abspath(path))
    need(folder.resolve() == folder and path.resolve() == path, "LINKED_INPUT")
    verified(all((folder / name).is_file() for name in ("control.json", "policy.json", "previous.csv",
                                                        "current.csv")) and path.is_file(), "MISSING_INPUT")
    report = json.loads(local(path, 16 * 1024**2), object_pairs_hook=distinct)
    book = read_week(folder)
    if expect_week is not None:
        verified(checksum(book) == digest(expect_week), "WEEK_CHANGED")
    compare(book, report, expect)
    policy = book["policy"]
    verified(not policy["follows"] and not policy["restates"], "PRIOR_REQUIRED")
    weekly = record(book, ":memory:")
    held = Counter()
    for item in weekly["open"]:
        held[item["currency"]] += item["exposure_minor"]
    return dict(state=weekly["state"], report_sha256=expect, weekly_sha256=weekly["input_digest"],
                active=report["active"], deleted=report["deleted"], as_of=report["as_of"],
                known_at=report["known_at"], open_items=len(weekly["open"]), open_minor=dict(held))


def main():
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("folder")
    cli.add_argument("--report", required=True)
    cli.add_argument("--expect", required=True, metavar="SHA256", help="Independently retained report.sha256")
    cli.add_argument("--expect-week", metavar="SHA256", help="Independently retained normalized weekly input digest")
    args = cli.parse_args()
    try:
        result = review(args.folder, args.report, args.expect, args.expect_week)
    except Incomplete as exc:
        result = dict(state="UNVERIFIED", reason=str(exc))
    except (ValueError, OSError, RuntimeError, KeyError, TypeError, OverflowError, csv.Error, sqlite3.Error):
        result = dict(state="INVALID", reason="CHECK_INPUT")
    print(json.dumps(dict(result, schema="weekly-crm-cut/1", authority="none", external_actions=0),
                     sort_keys=True))
    return {"REVIEW": 0, "INVALID": 2, "HOLD": 3, "UNVERIFIED": 4}[result["state"]]


if __name__ == "__main__":
    raise SystemExit(main())
