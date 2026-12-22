from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

from .bridge import audit, control, HOME, note, trace


class Bridge(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)/"case"
        shutil.copytree(HOME/"fixture",self.folder)
        self.expected = json.loads((self.folder/"expected.json").read_text())
        self.config = self.folder/"case.json"
        self.original = json.loads(self.config.read_text())

    def write(self, data):
        self.config.write_text(json.dumps(data),encoding="utf-8")

    def test_reference_and_negative_exactly_match_without_reading_expected(self):
        (self.folder/"expected.json").unlink()
        result = audit(self.folder)
        self.assertEqual(result["result"],self.expected["valid"])
        self.assertIn("D42",note(result))
        held = audit(self.folder,filtered=True)
        self.assertEqual(held["result"],self.expected["filtered_previous"])
        self.assertFalse({"rows","control","snapshot_hash"} & held.keys())
        self.assertNotIn("$",note(held))

    def test_missing_stages_counts_and_same_size_substitution_hold(self):
        for field, bad in (("complete",False),("scope","qualified_only"),("source_rows",1)):
            obj = deepcopy(self.original)
            obj["inputs"]["current"][field] = bad
            self.write(obj)
            self.assertIsNone(audit(self.folder)["result"]["decomposition"])
        self.write(self.original)
        path = self.folder/"current.csv"
        path.write_text(path.read_text().replace("D42","D99"))
        self.assertEqual(audit(self.folder)["result"]["status"],"BLOCKED")

    def test_unknown_input_cannot_change_grain_currency_or_time(self):
        for key,bad in (("case_id","weekly-definition-change-v2"),("minor_units_per_dollar",1),
                        ("minor_units_per_dollar",100.0),("snapshot_timezone","local"),
                        ("synthetic",1),("new_key",0)):
            self.write({**self.original,key:bad})
            with self.assertRaises(ValueError):
                audit(self.folder)
        for field,bad in (("file","../current.csv"),("file","current.csv"),("as_of","2026-11-14T00:00:00Z"),
                          ("as_of","2026-11-01"),("source_rows",True),("complete",1)):
            obj = deepcopy(self.original)
            obj["inputs"]["previous"][field] = bad
            self.write(obj)
            with self.assertRaises(ValueError):
                audit(self.folder)

    def test_preserve_order_semantics_refuse_bad_exports(self):
        path = self.folder/"current.csv"
        text = path.read_text()
        original = audit(self.folder)
        header,a,b = text.splitlines()
        path.write_text("\n".join([header,b,a])+"\n")
        self.assertEqual(audit(self.folder),original)
        for old,new in (("D17","D42"),("D17","=A1"),("USD","EUR"),("1000000","10000.00"),
                        ("qualified","unknown"),("2026-12-10","2026-11-31"),("amount_minor","amount")):
            path.write_text(text.replace(old,new))
            with self.assertRaises(ValueError):
                audit(self.folder)

    def test_boundary_dates_and_stage_changes(self):
        previous = ("discovery","qualified","won","lost")
        left = [("2026-09-30",False),("2026-10-01",True),("2026-12-31",True),("2027-01-01",False)]
        for stage in previous:
            for next_stage in previous:
                for when,inside in left:
                    p = {"previous":{"x":(stage,101,when)}, "current":{"x":(next_stage,203,when)}}
                    row, = trace(self.original,p)
                    before = 101*inside
                    after = 203*inside
                    po = before*(stage=="qualified")
                    pn = before*(stage in previous[:2])
                    co = after*(next_stage=="qualified")
                    cn = after*(next_stage in previous[:2])
                    self.assertEqual(row["movement_under_old"],co-po)
                    self.assertEqual(row["movement_under_new"],cn-pn)
                    self.assertEqual(row["interaction"],cn-pn-co+po)

    def test_independent_control_rejects_a_cent_even_with_balanced_aggregate(self):
        def altered(c,data):
            first,second = control(c,data)
            return [(*first[:1],first[1]+1,*first[2:]),(*second[:1],second[1]-1,*second[2:])]
        with mock.patch("cases.weekly.bridge.control",side_effect=altered):
            with self.assertRaisesRegex(ValueError,"SQL_MISMATCH"):
                audit(self.folder)

    def test_export_refuses_overwrite_and_filtered_exit_is_distinct(self):
        path = self.folder/"note.json"
        cmd = [sys.executable,"-B","-m","cases.weekly","--json","--out",str(path)]
        def invoke(*args):
            return subprocess.run(cmd+list(args),cwd=HOME.parents[1],capture_output=True).returncode
        self.assertEqual(invoke("--filtered"),3)
        self.assertEqual(invoke(),2)
        self.assertEqual(json.loads(path.read_text())["result"],self.expected["filtered_previous"])
