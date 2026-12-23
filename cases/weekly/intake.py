"""Read ordinary CRM snapshots. Only approved columns enter the normalized close."""
from collections import Counter, defaultdict
import csv
from datetime import datetime, timezone
from hashlib import sha256
from io import StringIO
import json
import re

from .bridge import LIMIT, day, distinct, local, need, shape
from .movement import check_policy, checksum, key, parse, read_week, verified


SIDES = ("previous", "current")
UNITS = ("USD", "EUR", "GBP", "CAD")
FIELDS = ("id", "status", "amount", "currency", "close")
CONTROL = {
    "coverage": "cut scope edition at steward complete pages_expected pages_received",
    "previous": "id", "current": "id", "events": "deal kind effective proof",
    "decisions": "issue action reviewer owner proof",
}
REMEDIES = {
    "COLUMNS": "Match the header width. Quote delimiters and embedded line breaks.",
    "BAD_ID": "Use an opaque, stable deal key of up to 80 characters.",
    "DUPLICATE_ID": "Reconcile every copy of this ID before comparing the two cuts.",
    "UNMAPPED_STAGE": "Review the exact stage label. Save a new map revision.",
    "AMOUNT": "Check the unit, grouping mark and decimal mark. No signs, rounding or symbols.",
    "CURRENCY": "Supply USD, EUR, GBP or CAD, or confirm one currency for both exports.",
    "CLOSE_DATE": "Use the chosen date format. Timestamps require an explicit offset.",
    "BAD_OWNER": "Use an opaque owner key, or leave blank for the reporting owner.",
}


def write_json(path, data):
    with path.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, sort_keys=True, indent=2, allow_nan=False)
        f.write("\n")


def write_csv(path, header, rows):
    with path.open("x", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header.split())
        writer.writerows(rows)


def labels(row):
    need(type(row) is list and 1 <= len(row) <= 256 and
         all(type(v) is str and v.strip() and len(v) <= 256 and v.isprintable() for v in row)
         and len({v.strip().casefold() for v in row}) == len(row), "AMBIGUOUS_HEADERS")
    return row


def plan(path):
    config = json.loads(local(path, 2**20), object_pairs_hook=distinct)
    shape(config, "schema profile policy snapshots")
    need(config["schema"] == "friday-plan/1", "PLAN_VERSION")
    stages = check_policy(config["policy"])
    shape(config["snapshots"], "previous current")
    profile = config["profile"]
    shape(profile, "map headers owner separator scale fixed_currency")
    shape(profile["headers"], "previous current")
    spec = profile["map"]
    shape(spec, "schema revision confirmed columns stages grouping decimal aliases time")
    need(spec["schema"] == "pipeline-map/1" and spec["confirmed"] is True and key(spec["revision"]),
         "CONFIRM_MAP")
    shape(spec["columns"], " ".join(FIELDS))
    fixed = profile["fixed_currency"]
    need((fixed is None and spec["columns"]["currency"] is not None) or
         (fixed in UNITS and spec["columns"]["currency"] is None), "CONFIRM_CURRENCY")
    required = [spec["columns"][v] for v in FIELDS if v != "currency" or fixed is None]
    if profile["owner"] is not None:
        required.append(profile["owner"])
    labels(required)
    for side in SIDES:
        need(set(required) <= set(labels(profile["headers"][side])), "MISSING_HEADER")
        need(re.fullmatch("[0-9a-f]{64}", config["snapshots"][side]), "FILE_DIGEST")
    need(profile["separator"] in (",", ";", "\t") and profile["scale"] in ("major", "minor"),
         "CONFIRM_UNITS")
    need(spec["decimal"] in (",", ".") and spec["grouping"] in ("", ",", ".", " ")
         and spec["decimal"] != spec["grouping"], "DECIMAL_OR_GROUPING")
    need(spec["time"] in ("calendar-date", "utc-date", "dmy", "mdy"), "DATE_CONVENTION")
    need(type(spec["aliases"]) is dict and all(key(k) and key(v) for k, v in spec["aliases"].items()),
         "ID_ALIASES")
    names = spec["stages"]
    need(type(names) is dict and 0 < len(names) <= 256 and all(
        k.strip() == k and 0 < len(k) <= 128 and re.fullmatch("[a-z][a-z0-9_-]{0,63}", v)
        for k, v in names.items()) and set(names.values()) == stages, "CHECK_STAGE_DICTIONARY")
    return config


def minor(value, profile):
    if profile["scale"] == "minor":
        need(re.fullmatch(r"[0-9]{1,10}", value), "AMOUNT")
        return int(value)
    m = profile["map"]
    group = m["grouping"]
    whole, sep, fraction = value.partition(m["decimal"])
    if group and group in whole:
        need(re.fullmatch(r"[0-9]{1,3}(?:" + re.escape(group) + r"[0-9]{3})+", whole), "AMOUNT")
        whole = whole.replace(group, "")
    need(re.fullmatch(r"[0-9]{1,8}", whole) and
         (not sep or re.fullmatch(r"[0-9]{1,2}", fraction)), "AMOUNT")
    return int(whole) * 100 + int(fraction.ljust(2, "0"))


def close_date(value, mode):
    if mode == "calendar-date":
        return day(value)
    if mode == "utc-date":
        need(re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}"
                          r"(?::[0-9]{2}(?:\.[0-9]{1,6})?)?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])",
                          value), "OFFSET_REQUIRED")
        return datetime.fromisoformat(value).astimezone(timezone.utc).date().isoformat()
    need(re.fullmatch(r"[0-9]{1,2}/[0-9]{1,2}/[0-9]{4}", value), "DATE")
    return datetime.strptime(value, "%d/%m/%Y" if mode == "dmy" else "%m/%d/%Y").date().isoformat()


def snapshot(path, side, config):
    need(not path.is_symlink() and path.is_file(), "MISSING_" + side.upper())
    with path.open("rb") as f:
        data = f.read(32 * 1024**2 + 1)
    need(len(data) <= 32 * 1024**2, "EXPORT_SIZE")
    profile = config["profile"]
    spec = profile["map"]
    rows = csv.reader(StringIO(data.decode("utf-8-sig"), newline=""),
                      delimiter=profile["separator"], strict=True)
    header = labels(next(rows, []))
    verified(header == profile["headers"][side], "REMAP_HEADERS_" + side.upper())
    verified(sha256(data).hexdigest() == config["snapshots"][side], "RECONFIRM_FILE_" + side.upper())
    pos = {k: header.index(v) for k, v in spec["columns"].items() if v is not None}
    if profile["owner"] is not None:
        pos["owner"] = header.index(profile["owner"])
    observed, faults, ids = {}, defaultdict(list), defaultdict(list)
    count = 0
    for number, values in enumerate(rows, 2):
        count += 1
        need(count <= LIMIT, "EXPORT_ROWS")
        if len(values) != len(header):
            faults[number].append(("row", "COLUMNS"))
            continue
        fields = {k: values[i].strip() for k, i in pos.items()}
        deal = spec["aliases"].get(fields["id"], fields["id"])
        try:
            ids[key(deal)].append(number)
        except ValueError:
            faults[number].append(("id", "BAD_ID"))
        stage = spec["stages"].get(fields["status"])
        if stage is None:
            faults[number].append(("status", "UNMAPPED_STAGE"))
        unit = (profile["fixed_currency"] or fields["currency"]).upper()
        if unit not in UNITS:
            faults[number].append(("currency", "CURRENCY"))
        try:
            amount = minor(fields["amount"], profile)
        except ValueError:
            faults[number].append(("amount", "AMOUNT"))
        try:
            closes = close_date(fields["close"], spec["time"])
        except (ValueError, OverflowError):
            faults[number].append(("close", "CLOSE_DATE"))
        owner = fields.get("owner", "")
        try:
            if owner:
                key(owner)
        except ValueError:
            faults[number].append(("owner", "BAD_OWNER"))
        if number not in faults:
            observed[number] = (deal, [stage, amount, unit, closes], owner)
    for copies in ids.values():
        if len(copies) > 1:
            for n in copies:
                faults[n].append(("id", "DUPLICATE_ID"))
    facts, owners, record = {}, {}, {}
    for n, (deal, row, owner) in observed.items():
        if n not in faults:
            facts[deal] = row
            record[deal] = n
            if owner:
                owners[deal] = owner
    ambiguous = sum(any(c in ("DUPLICATE_ID", "UNMAPPED_STAGE") for _, c in v) for v in faults.values())
    problems = [dict(cut=side, record=n, field=field, code=c, remedy=REMEDIES[c])
                for n, errors in sorted(faults.items()) for field, c in errors]
    dates = [x[3] for x in facts.values()]
    stats = dict(rows=count, accepted=len(facts), ambiguous=ambiguous, rejected=len(faults) - ambiguous,
                 earliest=min(dates, default=None), latest=max(dates, default=None),
                 currencies=dict(Counter(r[2] for r in facts.values())))
    return facts, owners, record, problems, stats


def inspect(paths, config):
    data = dict(policy=config["policy"])
    stats, issues, records, owners = {}, [], {}, {}
    for side in SIDES:
        data[side], assigned, records[side], problems, stats[side] = snapshot(paths[side], side, config)
        issues.extend(problems)
        owners.update(assigned)
    if owners:
        data["assignments"] = owners
    return data, records, stats, issues


def controls(folder, policy):
    """Only an independent source can attest to the roster. Never derive one from the deals."""
    single, inputs = folder / "control.json", folder / "control"
    verified(single.resolve() == single and inputs.resolve() == inputs, "USE_LOCAL_CONTROL")
    if single.exists() or single.is_symlink():
        verified(single.is_file() and not inputs.exists(), "CHOOSE_ONE_CONTROL")
        return parse(single)
    if not inputs.exists() and not inputs.is_symlink():
        return None
    verified(inputs.is_dir() and not inputs.is_symlink(), "CONTROL_DIRECTORY")

    def rows(name):
        path = inputs / (name + ".csv")
        if name in ("events", "decisions") and not path.exists():
            return []
        verified(path.is_file() and path.resolve() == path, "MISSING_CONTROL_" + name.upper())
        it = csv.reader(StringIO(local(path, 16 * 1024**2), newline=""), strict=True)
        fields = CONTROL[name].split()
        verified(next(it, []) == fields, "CONTROL_HEADER_" + name.upper())
        result = []
        for row in it:
            verified(len(result) < LIMIT and len(row) == len(fields), "CONTROL_ROWS_" + name.upper())
            result.append(dict(zip(fields, row, strict=True)))
        return result

    meta = rows("coverage")
    verified(len(meta) == 2 and {r["cut"] for r in meta} == set(SIDES)
             and meta[0]["steward"] == meta[1]["steward"], "CHECK_COVERAGE")
    out = dict(schema="close-control/1", scope=policy["scope"], edition=policy["edition"],
               steward=key(meta[0]["steward"]), events=rows("events"), decisions=rows("decisions"))
    for r in meta:
        side = r["cut"]
        verified(r["scope"] == policy["scope"] and r["edition"] == policy["edition"]
                 and r["at"] == policy[side] and r["complete"] == "true"
                 and re.fullmatch("[1-9][0-9]{0,7}", r["pages_expected"])
                 and r["pages_expected"] == r["pages_received"], "CHECK_COVERAGE_" + side.upper())
        out[side] = dict(at=r["at"], complete=True, ids=[x["id"] for x in rows(side)],
                         pages_expected=int(r["pages_expected"]), pages_received=int(r["pages_received"]))
    return out


def roster_issues(ctl, records):
    """Identify membership conflicts by record number. Never emit an ID in diagnostics."""
    problems = []
    for side in SIDES:
        ids = ctl[side]["ids"]
        need(type(ids) is list and len(ids) <= LIMIT, "ROSTER_SIZE")
        counts = Counter(key(k) for k in ids)
        for n, deal in enumerate(ids, 2):
            if counts[deal] > 1 or deal not in records[side]:
                code = "DUPLICATE_CONTROL_ID" if counts[deal] > 1 else "ABSENT_FROM_EXPORT"
                problems.append(dict(cut=side + "_roster", record=n, field="id", code=code,
                                     remedy="Check this roster entry with the steward."))
        for deal, n in records[side].items():
            if deal not in counts:
                problems.append(dict(cut=side, record=n, field="id", code="ABSENT_FROM_ROSTER",
                                     remedy="Check this export record against the independent population."))
    return problems


def normalize(folder, config, data):
    """Round trip through the existing weekly-cut/2 contract before recording anything."""
    folder.mkdir(mode=0o700)
    for side in SIDES:
        write_csv(folder / (side + ".csv"), "deal_id stage amount_minor currency close_date",
                  ([deal, *row] for deal, row in data[side].items()))
    for name in ("control", "policy", "assignments"):
        if name in data:
            write_json(folder / (name + ".json"), data[name])
    p, profile = config["policy"], config["profile"]
    digest = checksum(data)
    write_json(folder / "handoff.json", dict(schema="bridge-handoff/1", authority="none", external_actions=0,
               scope=p["scope"], edition=p["edition"], unit="hundredths", normalized_digest=digest,
               map_revision=profile["map"]["revision"], map_digest=checksum(profile),
               source_digests=config["snapshots"]))
    return read_week(folder, digest)
