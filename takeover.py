"""Rehearse a fictional handoff and the last two closes using Weekly Close projections."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

INDEX = "0f61ff64aca6b05f031372da1a065a1f696e54ae3cd83e8db56f1ee94524a712"
CASES = ("reference", "lost-page", "lost-notice", "seller-leak")
SCOPE = dict(fictional=True, authority="none", external_actions=0, model=None,
             human_timings=None, human_completion=None)


def checked(path, pin):
    with path.open("rb") as stream:
        raw = stream.read(2**20 + 1)
    if len(raw) > 2**20 or sha256(raw).hexdigest() != pin:
        raise ValueError("Edition mismatch")
    return raw


def sources(directory):
    index = json.loads(checked(directory / "manifest.json", INDEX))
    hub = index["products"]["ai-gtm-co/revenue-skills"]["files"]
    weekly = index["products"]["ai-gtm-co/weekly-close"]["files"]
    checked(ROOT / "quarter_views.py", weekly["quarter_views.py"])
    register = json.loads(checked(directory / "register.json", hub["examples/quarter/register.json"]))
    return register, index["expected"]["snapshots"]


def project(register, case):
    """Use the quarter's migrated page layout and a fixed commercial exception schedule."""
    from quarter_views import view

    restored = register["restored_at_W08"].copy()
    if case == "lost-page":
        del restored["W06"]
    controls = register["controls_minor"].copy()
    missing, active, cuts = {}, {}, {}
    for week, cut in enumerate(register["cuts"][3:], 4):
        pages = {deal: amount for amount, deal in cut["pages"]}
        if "R-17" not in pages:
            missing[cut["id"]] = [controls["R-17"], "R-17"]
            active.setdefault("missing-page", week)
        if week == 8:
            # The revised signed unit price applies only to the new edition.
            controls["R-17"] = 11000
            active.pop("missing-page")
            active.update(notice=week, price=week)
        if week == 9:
            active["deadline"] = week
        if week == 11:
            active["staffing"] = week
        if week == 13 and case == "lost-notice":
            del active["notice"]
        if week not in (6, 7, 8, 11, 12, 13):
            continue
        tasks = [dict(case_id="R-17", kind=k, opened=v) for k, v in active.items()]
        views = {}
        for role in ("manager", "controller", "seller-a", "seller-b"):
            seller = role if role.startswith("seller-") else None
            views[role] = view(week, controls, pages, tasks, "seller" if seller else role,
                               seller, restrictions={"R-17": "opt-out"})
        if week == 12 and case == "seller-leak":
            views["seller-b"]["rows"].append(views["seller-a"]["rows"][0])
        cuts[cut["id"]] = views
    return dict(schema="takeover-briefing/1", **SCOPE, case=case, manifest_sha256=INDEX,
                missing=missing, restored=restored, cuts=cuts)


def isolated(views, seller):
    manager = views["manager"]
    work = [item for item in manager["work"] if item["seller"] == seller]
    rows = [row for row in manager["rows"] if row["seller"] == seller]
    expected = dict(schema="quarter-view/1", week=manager["week"], role="seller", seller=seller,
                    rows=rows, work=work, oldest=work[0] if work else None,
                    state="HOLD" if work else "REVIEW", fictional=True, authority="none", external_actions=0)
    forbidden = ("R-09", "seller-b", "EUR", "9000") if seller == "seller-a" else (
        "R-17", "seller-a", "USD", "12000", "11000", "opt-out")
    return views[seller] == expected and len(rows) == 1 and not any(
        term in json.dumps(views[seller]) for term in forbidden)


def assess(briefing, summaries):
    cuts = briefing["cuts"]
    findings = []

    def record(feature, owner, source, requirement, passed):
        status = "inconclusive" if passed is None else "verified" if passed else "failed"
        findings.append(dict(feature=feature, owner=owner, source=source, requirement=requirement,
                             classification=status, critical=True))

    manager = {key: cut["manager"] for key, cut in cuts.items()}
    old, new = manager["W06"], manager["W07"]
    first = new["oldest"]
    record("handoff", "close-lead", "W06/W07 manager",
           "Transfer the same controller task, original page and opening date to operator-2.",
           old["operator"] == "operator-1" and new["operator"] == "operator-2"
           and new["takeover"]["resume_from"] == "W06" and new["takeover"]["previous"] == old["operator"]
           and first == dict(old["oldest"], age_days=21) and old["oldest"]["age_days"] == 14
           and first["source"] == "W04/R-17/missing-page/page-2" and first["owner"] == "controller"
           and first["task"] == "R-17/missing-page" and first["seller"] == "seller-a")
    for key, views in cuts.items():
        week = int(key[1:])
        expected = summaries[week-1]
        desk = manager[key]
        record("handoff", "close-lead", key + " manager",
               "Match the frozen cut, operator, state, oldest source and next owner.",
               [key, desk["operator"], desk["state"], desk["oldest"]["source"], desk["oldest"]["owner"]]
               == [expected[k] for k in ("id", "operator", "state", "oldest", "next_owner")])
        ledger = views["controller"]["reconciliation"]
        usd = (12000, None, "missing") if week < 8 else (11000, 11000, "matched")
        record("reconciliation", "controller", key + " controller",
               "Keep EUR at 9000. Distinguish missing USD from the revised 11000-cent price.",
               ledger == {"EUR": dict(expected_minor=9000, observed_minor=9000, status="matched"),
                          "USD": dict(expected_minor=usd[0], observed_minor=usd[1], status=usd[2])})
        record("seller-export", "access-controller", key + " seller-a and seller-b",
               "Each seller receives only their own rows and tasks. R-17 stays opted out.",
               all(isolated(views, seller) for seller in ("seller-a", "seller-b"))
               and views["seller-a"]["rows"][0]["marketing"] == "opt-out")
    restored = briefing["restored"] == briefing["missing"] == {
        f"W{i:02}": [12000, "R-17"] for i in range(4, 8)}
    page_ready = restored and [t["task"] for t in manager["W08"]["work"]] == [
        "R-17/notice", "R-17/price"]
    record("reconciliation", "controller", "W04-W07 pages and W08 work",
           "Require all four historical pages before accepting closure of the page task.",
           page_ready)
    expected_work = [("notice", "renewal-desk", 8), ("price", "pricing-desk", 8),
                     ("deadline", "renewal-desk", 9), ("staffing", "queue-manager", 11)]
    for week in (12, 13):
        key = f"W{week}"
        work = manager[key]["work"]
        previous = manager[f"W{week-1}"]["work"]
        record("carry-forward", "renewal-desk", key + " work",
               "Retain all four open holds with unchanged owners and sources. Age each by seven days.",
               work == [dict(t, age_days=t["age_days"] + 7) for t in previous]
               and [(t["task"], t["owner"], t["source"], t["age_days"]) for t in work] == [
                   (f"R-17/{kind}", owner, f"W{opened:02}/R-17/{kind}", 7*(week-opened))
                   for kind, owner, opened in expected_work])
    record("operator-readiness", "close-lead", "independent observation",
           "Observe an unaided second operator complete W12 and W13 and time the first useful answer.", None)
    record("support-transfer", "service-owner", "support rehearsal",
           "Obtain independent evidence of escalation, fallback and acceptance by a second maintainer.", None)
    blocked = sorted({r["feature"] for r in findings if r["critical"] and r["classification"] != "verified"})
    counts = {name: sum(r["classification"] == name for r in findings)
              for name in ("verified", "inconclusive", "failed")}
    return dict(schema="takeover-drill/1", **SCOPE, case=briefing["case"], manifest_sha256=INDEX,
                counts=counts, findings=findings, experimental=blocked,
                state="HOLD" if counts["failed"] else "REVIEW",
                page_closure="HOLD" if "reconciliation" in blocked else "REVIEW", first_exception=first,
                final_closes={k: dict(state=manager[k]["state"], work=manager[k]["work"])
                              for k in ("W12", "W13")})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quarter-dir", type=Path, default=ROOT.parent / "revenue-skills/examples/quarter")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--briefing", action="store_true", help="Multi-owner evidence without grading")
    mode.add_argument("--case", choices=CASES, default="reference")
    args = parser.parse_args()
    try:
        register, summaries = sources(args.quarter_dir)
        briefing = project(register, args.case)
        output = briefing if args.briefing else assess(briefing, summaries)
    except (OSError, ValueError, TypeError, LookupError):
        print(json.dumps(dict(**SCOPE, state="INVALID", owner="close-lead",
                              evidence_request="Check the quarter edition and restore matching files.")))
        return 2
    print(json.dumps(output, indent=2, sort_keys=True))
    return 3 if output.get("state") == "HOLD" else 0


if __name__ == "__main__":
    raise SystemExit(main())
