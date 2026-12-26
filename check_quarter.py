"""Role boundaries and the fictional week-seven transfer."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from quarter_views import view

CONTROLS = {"R-09": 9000, "R-17": 12000}
PAGES = {"R-09": 9000}
WORK = [dict(case_id="R-09", kind="staffing", opened=6),
        dict(case_id="R-17", kind="missing-page", opened=4,
             embedded={"owner": "seller-b", "rows": [{"deal": "R-09", "price": 9000}]})]


class Quarter(unittest.TestCase):
    def test_takeover(self):
        manager = view(7, CONTROLS, PAGES, WORK, "manager")
        self.assertEqual(manager["operator"], "operator-2")
        self.assertEqual(manager["oldest"]["age_days"], 21)
        self.assertEqual(manager["oldest"]["source"], "W04/R-17/missing-page/page-2")
        self.assertEqual(view(6, CONTROLS, PAGES, WORK, "manager")["operator"], "operator-1")
        finance = view(7, CONTROLS, PAGES, WORK, "controller")["reconciliation"]
        self.assertIsNone(finance["USD"]["observed_minor"])
        self.assertEqual(finance["EUR"]["observed_minor"], 9000)

    def test_isolation(self):
        a = view(7, CONTROLS, PAGES, WORK, "seller", "seller-a")
        self.assertEqual(a["oldest"]["owner"], "controller")
        self.assertNotRegex(json.dumps(a), "seller-b|R-09|9000|staffing|EUR|embedded")
        b = view(7, CONTROLS, PAGES, WORK, "seller", "seller-b")
        self.assertEqual(b["oldest"]["owner"], "queue-manager")
        self.assertNotRegex(json.dumps(b), "seller-a|R-17|12000|missing-page|USD")
        self.assertEqual(a, view(7, {**CONTROLS, "R-09": 123}, {"R-09": 123},
                                 WORK[1:], "seller", "seller-a"))
        self.assertEqual(b, view(7, CONTROLS, PAGES, WORK, "seller", "seller-b",
                                 restrictions={"R-17": "opt-out"}))

    def test_reject(self):
        for role, owner in (("seller", None), ("seller", "seller-c"), ("manager", "seller-b")):
            with self.assertRaises(ValueError):
                view(7, CONTROLS, PAGES, WORK, role, owner)
        for rows, issues in ((PAGES, []), (CONTROLS, WORK), (PAGES, WORK*2),
                             ({"R-09": 9001}, WORK), (PAGES, [dict(WORK[1], opened=8)])):
            with self.assertRaises(ValueError):
                view(7, CONTROLS, rows, issues, "controller")


if __name__ == "__main__":
    unittest.main()
