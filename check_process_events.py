"""Check recording cuts, linked objects and incomplete observation handling offline."""
from copy import deepcopy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from process_events import export


def main():
    sample = json.loads((ROOT / "cases/inbound.json").read_bytes())
    full = export(sample)
    assert export(full["source"]) == full and full["meetings"] == 1
    log = {e["event_id"]: e for e in full["events"]}
    assert log["E3"]["object_roles"] == dict(lead=["L1", "L2"], account=["A1"],
                                             opportunity=["O1", "O2"], queue=None)
    assert not log["E12"]["active"] and log["E3"]["late"]
    assert all(c["confidence"] == "high" for c in full["cases"])
    case = full["cases"][3]
    assert case["minutes_observed"] == dict(waiting=13, blocked=27, service=10)
    assert case["arrived_at"] == "2027-03-14T06:35:00Z" and case["queue"] == "Q2"
    assert case["variant"].count("transfer") == 2

    for time, expected in (("07:00", 1), ("07:01", 0), ("07:02", 1)):
        early = export(dict(sample, as_of=f"2027-03-14T{time}:00Z"))
        assert early["meetings"] == expected and export(early["source"]) == early
        assert all(e["recorded_at"] <= early["source"]["as_of"] for e in early["source"]["events"])
    for key, gap in (("E1", "arrival"), ("E9", "start"), ("E13", "complete")):
        packet = export(dict(sample, events=[e for e in sample["events"] if e["event_id"] != key]))
        first = packet["cases"][0]
        assert first["confidence"] == "low" and gap in first["missing"]
        if gap == "start":
            assert first["minutes_observed"]["unclassified"] == 29
    for changes in (dict(event_id="E2"), dict(scope="S2"), dict(leads=["L99"]),
                    dict(leads=["L1", "L1"]), dict(recorded_at="2027-03-14T06:00:00Z"),
                    dict(label="fictional-label"), dict(correction_of="E2")):
        invalid = deepcopy(sample)
        invalid["events"][0].update(changes)
        try:
            export(invalid)
        except ValueError:
            continue
        raise AssertionError(changes)
    print("PASS recording cuts, linked meetings, elapsed minutes, missing evidence and scope")


if __name__ == "__main__":
    main()
