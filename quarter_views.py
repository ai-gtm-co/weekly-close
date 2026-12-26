"""Reconcile the fictional quarter roster and project one role at a time."""

# The trusted roster owns the seller and page assignment. No imported display
# text, HTML, evidence payload or aggregate is copied into a seller export.
ROSTER = {"R-17": ("seller-a", 2, "USD"), "R-09": ("seller-b", 1, "EUR")}
TASKS = {
    "missing-page": ("controller", "Recover the original page and reconcile the cut."),
    "notice": ("renewal-desk", "Check the signed channel and obtain the exception disposition."),
    "price": ("pricing-desk", "Review the changed quote and the infeasible demand."),
    "deadline": ("renewal-desk", "Establish whether portal notice was delivered on time."),
    "staffing": ("queue-manager", "Recheck capacity before changing dispatch."),
}


def require(ok):
    if not ok:
        raise ValueError("Invalid fictional close")


def view(week, controls, pages, exceptions, role, seller=None, *, restrictions=None):
    """Controls are independent unit prices in minor units, one per deal."""
    require(type(week) is int and 1 <= week <= 13 and role in ("manager", "controller", "seller"))
    require((role == "seller" and seller in {r[0] for r in ROSTER.values()})
            or (role != "seller" and seller is None))
    require(set(controls) == set(ROSTER) and pages.keys() <= ROSTER.keys())
    restrictions = {} if restrictions is None else restrictions
    require(restrictions.keys() <= ROSTER.keys()
            and all(value in ("opt-out", "unknown") for value in restrictions.values()))
    require(all(type(v) is int and 0 < v < 10**9 for v in [*controls.values(), *pages.values()]))
    rows = []
    for case, (owner, page, currency) in ROSTER.items():
        if seller and seller != owner:
            continue
        expected, actual = controls[case], pages.get(case)
        require(actual is None or actual == expected)
        rows.append(dict(case_id=case, seller=owner, page=page, currency=currency,
                         marketing=restrictions.get(case, "unknown"),
                         expected_minor=expected, observed_minor=actual,
                         status="missing" if actual is None else "matched"))
    work, seen = [], set()
    for issue in exceptions:
        case, kind, opened = issue["case_id"], issue["kind"], issue["opened"]
        require(case in ROSTER and kind in TASKS and type(opened) is int and 1 <= opened <= week
                and (case, kind) not in seen)
        seen.add((case, kind))
        owner, page, _ = ROSTER[case]
        if seller and owner != seller:
            continue
        assignee, action = TASKS[kind]
        source = f"W{opened:02}/{case}/{kind}"
        if kind == "missing-page":
            source += f"/page-{page}"
        work.append(dict(task=f"{case}/{kind}", case_id=case, seller=owner, owner=assignee,
                         opened=opened, age_days=7*(week-opened), source=source, next_action=action))
    for row in rows:
        require((row["status"] == "missing") == ((row["case_id"], "missing-page") in seen))
    work.sort(key=lambda r: (r["opened"], r["task"]))
    result = dict(schema="quarter-view/1", week=week, role=role, fictional=True,
                  state="HOLD" if work else "REVIEW", oldest=work[0] if work else None,
                  work=work, rows=rows, external_actions=0, authority="none")
    if role == "seller":
        return dict(result, seller=seller)
    if role == "controller":
        result["reconciliation"] = {
            row["currency"]: dict(expected_minor=row["expected_minor"],
                                  observed_minor=row["observed_minor"], status=row["status"])
            for row in rows
        }
    else:
        result["operator"] = "operator-1" if week < 7 else "operator-2"
        if week == 7:
            result["takeover"] = dict(previous="operator-1", resume_from="W06",
                                      first_check="Compare open task IDs and original sources with W06.")
    return result
