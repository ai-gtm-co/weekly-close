"""Export a fictional inbound history as of a recording cut."""
import argparse
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from cases.weekly.bridge import distinct, local, need, shape, stamp

TYPES = {"arrival", "transfer", "hold", "approval", "start", "complete", "meeting", "retract"}


def minute(value):
    need(stamp(value).endswith(":00Z"), "MINUTE")
    return datetime.fromisoformat(value)


def identifier(value, prefix):
    need(type(value) is str and re.fullmatch(prefix + "[1-9][0-9]{0,5}", value), "ID")


def digest(obj):
    return sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def history(case, events, cut):
    state, queue, last = None, None, None
    times = dict(waiting=0, blocked=0, service=0)
    missing, path, refs = [], [], []
    arrival = release = finish = None
    for event in events:
        kind, when = event["event_type"], event["occurred_at"]
        refs.append(event["event_id"])
        if kind == "meeting":
            continue
        path.append(kind)
        if state == "done":
            missing.append("activity_after_completion")
            continue
        if last:
            bucket = state
            if ((kind == "complete" and state != "service")
                    or (kind == "approval" and state != "blocked")
                    or (kind == "start" and state != "waiting")):
                bucket = "unclassified"
            times[bucket] = times.get(bucket, 0) + int((minute(when) - minute(last)).total_seconds() // 60)
        elif kind != "arrival":
            missing.append("arrival")
            state = "waiting"
        last = when
        current = event["object_roles"]["queue"]
        if queue and current != queue and kind != "transfer":
            missing.append("transfer")
        queue = current
        if kind == "arrival":
            if state:
                missing.append("duplicate_or_late_arrival")
            else:
                arrival = release = when
                state = "waiting"
        elif kind == "transfer":
            if state == "service":
                missing.append("service_end")
            release = when
        elif kind == "hold":
            if state != "waiting":
                missing.append("hold_transition")
            state = "blocked"
        elif kind == "approval":
            if state != "blocked":
                missing.append("hold")
            state, release = "waiting", when
        elif kind == "start":
            if state != "waiting":
                missing.append("approval" if state == "blocked" else "duplicate_start")
            state = "service"
        elif kind == "complete":
            if state != "service":
                missing.append("start")
            state, finish = "done", when
    if state != "done":
        if not state:
            missing.append("arrival")
        else:
            times[state] += int((minute(cut) - minute(last)).total_seconds() // 60)
        if state == "blocked":
            missing.append("approval")
        if state != "service":
            missing.append("start")
        missing.append("complete")
    if arrival and finish and times["service"] != case["minutes"]:
        missing.append("service_duration_mismatch")
    return dict(**case, queue=queue, arrived_at=arrival, ready_at=release, completed_at=finish,
                variant=path, evidence=refs, minutes_observed=times, missing=sorted(set(missing)),
                confidence="low" if missing else "high")


def export(source):
    shape(source, "schema fictional scope as_of cases events")
    need(source["schema"] == "inbound-history/1" and source["fictional"] is True, "SOURCE")
    identifier(source["scope"], "S")
    cut = minute(source["as_of"])
    roster = {}
    need(type(source["cases"]) is list and 1 <= len(source["cases"]) <= 40, "CASES")
    for case in source["cases"]:
        shape(case, "lead account opportunity territory minutes sla")
        for field, prefix in zip(("lead", "account", "opportunity", "territory"), "LAOT"):
            identifier(case[field], prefix)
        for key in ("minutes", "sla"):
            need(type(case[key]) is int and 1 <= case[key] <= 1440, "DURATION")
        need(case["lead"] not in roster, "DUPLICATE_LEAD")
        roster[case["lead"]] = case

    rows = source["events"]
    need(type(rows) is list and len(rows) <= 1000, "EVENTS")
    seen, withdrawn, visible = {}, set(), []
    for row in rows:
        shape(row, "event_id scope event_type occurred_at recorded_at leads queue correction_of")
        key, kind, leads = row["event_id"], row["event_type"], row["leads"]
        identifier(key, "E")
        need(key not in seen and kind in TYPES and row["scope"] == source["scope"], "EVENT")
        need(type(leads) is list and 1 <= len(leads) == len(set(leads)) and
             all(k in roster for k in leads), "LINK")
        occurred, recorded = minute(row["occurred_at"]), minute(row["recorded_at"])
        need(occurred <= recorded, "CLOCK")
        if kind == "retract":
            target = row["correction_of"]
            old = seen.get(target)
            need(old and old["event_type"] != "retract" and target not in withdrawn
                 and old["leads"] == leads and old["queue"] == row["queue"]
                 and minute(old["recorded_at"]) <= occurred, "RETRACTION")
            if recorded <= cut:
                withdrawn.add(target)
        else:
            need(row["correction_of"] is None, "CORRECTION")
            if kind == "meeting":
                need(row["queue"] is None, "MEETING")
            else:
                identifier(row["queue"], "Q")
                need(len(leads) == 1, "SINGLE_LEAD")
        seen[key] = row
        if recorded <= cut:
            visible.append(row)

    # Rebuild the extract without future records. Source order breaks same-minute ties.
    snapshot = dict(source, events=visible)
    log = []
    for row in sorted(visible, key=lambda r: r["occurred_at"]):
        roles = {name: sorted({roster[k][name] for k in row["leads"]})
                 for name in ("lead", "account", "opportunity")}
        log.append(dict(event_id=row["event_id"], event_type=row["event_type"],
                        occurred_at=row["occurred_at"], recorded_at=row["recorded_at"],
                        late=row["recorded_at"] > row["occurred_at"],
                        object_roles=dict(**roles, queue=row["queue"]), correction_of=row["correction_of"],
                        active=row["event_id"] not in withdrawn and row["event_type"] != "retract"))
    active = [event for event in log if event["active"]]
    cases = [history(case, [e for e in active if key in e["object_roles"]["lead"]], source["as_of"])
             for key, case in sorted(roster.items())]
    packet = dict(schema="process-events/1", source=snapshot, events=log,
                  meetings=sum(e["event_type"] == "meeting" for e in active),
                  cases=cases, authority="none", external_actions=0)
    return dict(**packet, evidence_digest=digest(packet))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--save", type=Path, required=True)
    args = p.parse_args()
    try:
        result = export(json.loads(local(args.source, 2**20), object_pairs_hook=distinct))
        out = args.save.absolute()
        need(out.suffix == ".json" and out.resolve() == out and not out.is_relative_to(ROOT)
             and not any((d / ".git").exists() for d in out.parents), "PRIVATE_OUTPUT")
        with out.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(json.dumps(result, indent=2, sort_keys=True) + "\n")
        print(json.dumps(dict(state="EXPORTED", cases=len(result["cases"]), meetings=result["meetings"],
                              authority="none", external_actions=0)))
    except (ValueError, OSError, TypeError, RecursionError, OverflowError):
        print(json.dumps(dict(state="INVALID", authority="none", external_actions=0)))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
