"""Exercise the offline verifier with the fictional CRM Diff three-CRM example."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from cases.weekly.movement import checksum

PIN = "5a54f252f36da71d0110873b07214a566bba2747fe0c0998e6abf17577160eac"
REPORT = json.loads((ROOT / "cases/three-crm.json").read_bytes())
HEADER = "deal_id,stage,amount_minor,currency,close_date\n"
ROWS = "D25,qualified,1250000,USD,2026-11-11\nD26,lost,800000,EUR,2027-01-01\n"
EXIT = "D27,qualified,731,GBP,2026-11-17\n"


class Cut(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name).resolve()
        first = ROOT / "cases/weekly/weeks/first"
        self.policy = json.loads((first / "policy.json").read_bytes())
        self.policy.update(scope="demo-ledger", previous="2026-10-27T12:00:00Z", current=REPORT["as_of"])
        self.control = json.loads((first / "control.json").read_bytes())
        self.control.update(scope=self.policy["scope"], events=[])
        for side in ("previous", "current"):
            self.control[side].update(at=self.policy[side], ids=["D25", "D26"])
            self.write(side + ".csv", HEADER + ROWS)

    def write(self, name, data):
        (self.folder / name).write_text(data, encoding="utf-8")

    def check(self, state, reason=None, report=REPORT, expect=PIN, week=None):
        self.write("policy.json", json.dumps(self.policy))
        self.write("control.json", json.dumps(self.control))
        self.write("report.json", json.dumps(report) if isinstance(report, dict) else report)
        extra = [] if week is None else ["--expect-week", week]
        run = subprocess.run([sys.executable, "-I", "-B", "-S", ROOT / "crm_cut.py", self.folder,
                              "--report", self.folder / "report.json", "--expect", expect, *extra],
                             capture_output=True, timeout=15)
        self.assertEqual(run.stderr, b"")
        result = json.loads(run.stdout)
        self.assertEqual(run.returncode, {"REVIEW": 0, "INVALID": 2, "HOLD": 3, "UNVERIFIED": 4}[state], result)
        self.assertEqual((result["state"], result.get("reason")), (state, reason))
        self.assertEqual((result["authority"], result["external_actions"]), ("none", 0))
        return result

    def test_weekly_fields_require_a_separate_reference(self):
        baseline = self.check("REVIEW")
        pin = baseline["weekly_sha256"]
        self.assertEqual(self.check("REVIEW", week=pin), baseline)
        self.check("INVALID", "CHECK_INPUT", week="bad")
        for changed in (ROWS.replace("2026-11-11", "2027-01-11"), ROWS.replace("qualified", "lost")):
            self.write("current.csv", HEADER + changed)
            self.assertNotEqual(self.check("REVIEW")["weekly_sha256"], pin)
            blocked = self.check("UNVERIFIED", "WEEK_CHANGED", week=pin)
            self.assertNotIn("weekly_sha256", blocked)

    def test_match_and_missing_evidence(self):
        result = self.check("REVIEW")
        self.assertEqual((result["active"], result["deleted"], result["open_items"]), (2, 1, 0))
        self.write("previous.csv", HEADER + ROWS + EXIT)
        self.control["previous"]["ids"].append("D27")
        held = self.check("HOLD")
        self.assertEqual((held["open_items"], held["open_minor"]), (1, {"GBP": 731}))
        self.control["events"].append(dict(deal="D27", kind="exited", effective="2026-11-03T00:15:00Z",
                                           proof="fictional-exit"))
        self.check("REVIEW")

    def test_actual_rows_and_controls(self):
        for rows in (ROWS.replace("800000", "800001"), ROWS.replace("EUR", "GBP"),
                     ROWS.replace("D25", "tmp").replace("D26", "D25").replace("tmp", "D26")):
            self.write("current.csv", HEADER + rows)
            self.check("UNVERIFIED", "AMOUNT_OR_CURRENCY")
        self.write("current.csv", HEADER + ROWS.replace("D26", "D28"))
        self.check("UNVERIFIED", "ROSTER_MISMATCH_CURRENT")
        self.control["current"]["ids"] = ["D25", "D28"]
        self.check("UNVERIFIED", "ACTIVE_ROSTER")
        self.write("current.csv", HEADER + ROWS + EXIT)
        self.control["current"]["ids"] = ["D25", "D26", "D27"]
        self.check("UNVERIFIED", "TOMBSTONE_PRESENT")

    def test_weekly_validation(self):
        self.control["current"]["complete"] = False
        self.check("UNVERIFIED", "INCOMPLETE_CURRENT")
        self.control["current"]["complete"] = True
        self.policy["follows"] = "prior"
        self.check("UNVERIFIED", "PRIOR_REQUIRED")
        self.policy["follows"] = None
        self.write("current.csv", HEADER + ROWS.replace("lost", "unknown"))
        self.check("INVALID", "CHECK_INPUT")

    def test_pin_and_parsing(self):
        self.check("UNVERIFIED", "REPORT_CHANGED", expect="0" * 64)
        self.check("UNVERIFIED", "REPORT_CHANGED", dict(REPORT, deleted=0))
        self.check("INVALID", "CHECK_INPUT", '{"active":2,' + json.dumps(REPORT)[1:])

    def check_rehashed(self, report, reason):
        del report["sha256"]
        pin = checksum(report)
        self.check("INVALID" if reason == "CHECK_INPUT" else "UNVERIFIED", reason,
                   dict(report, sha256=pin), pin)

    def test_rehashed_report(self):
        for changes, reason in [
            (dict(schema="deal-reconciliation/1"), "CHECK_INPUT"),
            (dict(scope="0" * 64), "SCOPE"), (dict(as_of=REPORT["known_at"]), "CUT_CLOCK"),
            (dict(state="HOLD"), "REVIEW_ONLY"), (dict(authority="write"), "REVIEW_ONLY"),
            (dict(certified=1), "REVIEW_ONLY"), (dict(external_actions=False), "REVIEW_ONLY"),
            (dict(deleted=True), "COUNTS"), (dict(population_sha256="0" * 64), "POPULATION_CHANGED"),
            (dict(evidence=dict(REPORT["evidence"], warehouse={})), "SOURCE_SET"),
        ]:
            with self.subTest(reason=reason):
                self.check_rehashed(dict(REPORT, **changes), reason)

    def test_source_evidence(self):
        for change, reason in [(dict(profile="warehouse-deal/1"), "SOURCE_PROFILE"),
                               (dict(population_sha256="0" * 64), "SOURCE_POPULATION"),
                               (dict(positions={}), "SOURCE_ROSTER")]:
            report = deepcopy(REPORT)
            report["evidence"]["zoho"].update(change)
            self.check_rehashed(report, reason)
        report = deepcopy(REPORT)
        del report["evidence"]["zoho"]
        self.check_rehashed(report, "SOURCE_SET")

    def test_tombstone_and_clock(self):
        for change, reason in [(dict(amount_minor=0), "CHECK_INPUT"),
                               (dict(observed_at="2026-11-04T12:00:01Z"), "FACT_CLOCK")]:
            report = deepcopy(REPORT)
            next(row for row in report["population"].values() if row["deleted"]).update(change)
            report["population_sha256"] = checksum(report["population"])
            for source in report["evidence"].values():
                source["population_sha256"] = report["population_sha256"]
            self.check_rehashed(report, reason)


if __name__ == "__main__":
    unittest.main()
