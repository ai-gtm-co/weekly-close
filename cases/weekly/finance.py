"""An offline, printable finance brief. Only the aggregate contract reaches this renderer."""
from pathlib import Path

from .intake import write_json
from .pack import brief


REASONS = dict(
    created="New deals", scope_in="Entered scope", exited="Exited the book", scope_out="Left scope",
    unexplained_out="Missing at close", unexplained_in="New to the file", currency_in="Changed into currency",
    currency_out="Changed out", won="Closed won", lost="Closed lost", reopened="Reopened",
    slipped_later="Slipped past end", pulled_in="Pulled into period", moved_before_window="Moved before start",
    entered_from_earlier="Moved in from earlier", reclassified="Stage changes", resized="Amount changes",
    retained="Retained",
)


def amount(n, signed=False):
    whole, part = divmod(abs(n), 100)
    return ("−" if n < 0 else "+" if signed and n else "") + f"{whole:,}.{part:02d}"


def as_of(instant):
    return instant[:10] + " at " + instant[11:19] + " UTC"


def bridge(row):
    """Render cumulative positions, with the business bridge and the rule effect on one scale."""
    series = [("Opening", 0, row["previous_old"], "total")]
    running = row["previous_old"]
    for reason, value in sorted(row["flows"].items(), key=lambda v: (-v[1], v[0])):
        if value:
            group = "unknown" if reason.startswith("unexplained_") else "gain" if value > 0 else "loss"
            series.append((REASONS[reason], running, running + value, group))
            running += value
    series.extend([("Basis change", running, row["current_new"], "rule"),
                   ("Closing", 0, row["current_new"], "total")])
    high = max(1, *(max(a, b) for label, a, b, style in series))
    out = []
    for label, a, b, style in series:
        left, width = 100 * min(a, b) / high, 100 * abs(b - a) / high
        mark = (f'<span style="left:{left:.5f}%;width:{width:.5f}%"></span>' if a != b else "")
        out.append(f'<div class="bar {style}"><span>{label}</span><i aria-hidden="true">{mark}</i>'
                   f'<b>{amount(b-a, style != "total")}</b></div>')
    return "".join(out)


def population(row):
    rows = []
    for field, title in (("included", "In the reported figure"), ("outside", "Outside dates"),
                         ("closed", "Already closed"), ("other_stage", "Other stages")):
        cells = [f'<th scope="row">{title}</th>']
        for p in ("previous", "current"):
            counts = row["population"][p]
            cells.append(f'<td>{counts.get(field, 0):,}<span>{amount(counts.get(field+"_minor", 0))}</span></td>')
        rows.append("<tr>" + "".join(cells) + "</tr>")
    return "".join(rows)


def unit_block(unit, row, report):
    old, new = row["movement_old"], row["movement_new"]
    delta, basis = row["headline"], row["definition_current"]
    if old and new and (old > 0) != (new > 0):
        advice = "The two rules disagree on direction. Choose a consistent basis before describing growth."
    elif delta and (not old or (delta > 0) != (old > 0)):
        advice = "The headline gives a different signal from the opening rule. Lead with the same-rule figure."
    elif basis:
        advice = f"The closing rule adds {amount(basis)} to the same-rule change." if basis > 0 else (
                  f"The closing rule reduces the same-rule change by {amount(-basis)}.")
    elif old != new:
        advice = "The rule change affects the opening balance. Compare both dates on one basis."
    else:
        advice = "Both constant-rule comparisons give the same movement."
    flag = ""
    if row["open"]:
        noun = "unverified difference" if report["state"] == "EXPLORATORY" else "open case"
        flag = (f'<p class="warning">{row["open"]:,} {noun}{"s" if row["open"] != 1 else ""} · '
                f'{unit} {amount(row["exposure_minor"])} of gross exposure. '
                + (f'{row["overdue"]:,} past due at this cut. ' if report["independent_roster"] else "")
                + "Confirm the source evidence before calling this a gain or loss.</p>")
    correction = ""
    if report["correction"]:
        correction = (f'<p class="change">Revised close &nbsp; {amount(row["prior_closing"] or 0)} → '
                      f'{amount(row["current_new"])} &nbsp; ({amount(row["restatement_delta"] or 0, True)})</p>')
    return f"""
<section id="currency-{unit}">
<div class="units"><h2>{unit}</h2><span>Reported change</span><strong>{amount(delta, True)}</strong></div>
{correction}<p class="advice">{advice}</p>{flag}
<div class="split"><div>
<h3>What moved the balance?</h3>
{bridge(row)}
<p class="note">Opening rule for deal movements, then the closing rule on the final cut.
Hatching marks a change without membership evidence. Residual {amount(row["residual"])}.</p>
</div><div>
<h3>Hold the rule constant</h3>
<table><thead><tr><th>Basis</th><th>Opening</th><th>Closing</th></tr></thead>
<tbody><tr><th scope="row">First rule</th><td>{amount(row["previous_old"])}</td><td>{amount(row["current_old"])}</td></tr>
<tr><th scope="row">Last rule</th><td>{amount(row["previous_new"])}</td><td>{amount(row["current_new"])}</td></tr>
</tbody></table>
<div class="pair"><div>First rule<b>{amount(old, True)}</b></div><div>Last rule<b>{amount(new, True)}</b></div></div>
<p class="note">Interaction <b>{amount(row["interaction"], True)}</b> is the gap between these changes.
The bridge already balances. Do not add it again.</p>
</div></div>
<details open><summary>Included and excluded deals</summary>
<table><thead><tr><th>Rows and value</th><th>Opening</th><th>Closing</th></tr></thead>
<tbody>{population(row)}</tbody></table>
<p class="note">Each deal appears once per cut. Exclude dates outside the window first, then closed deals,
then stages outside that date’s rule. Amounts stay in {unit}.</p></details>
</section>"""


def overview(summary):
    if not summary:
        return ""
    fields = [("movement_old", "Same rule"), ("definition_current", "Rule effect"), ("headline", "Reported Δ"),
              ("current_new", "Closing"), ("exposure_minor", "Open exposure")]
    rows = []
    for unit, row in summary.items():
        cells = "".join(f'<td data-label="{name}">{amount(row[k], i < 3)}</td>'
                        for i, (k, name) in enumerate(fields))
        rows.append(f'<tr><th scope="row"><a href="#currency-{unit}">{unit}</a></th>{cells}</tr>')
    return ('<table class="overview"><caption>Change by currency</caption><thead><tr><th>Currency</th>'
            + "".join(f'<th scope="col">{name}</th>' for k, name in fields)
            + '</tr></thead><tbody>' + "".join(rows) + '</tbody></table>')


def page(report):
    style = (Path(__file__).parent / "finance.css").read_text(encoding="utf-8")
    t = report["state"]
    fiction = "Fictional rehearsal" if report["synthetic"] else "Private financial data"
    status = "Review recorded " + as_of(report["signed_at"]) if report["signed_at"] else "Awaiting review"
    counts = report["rows"]
    before, after = counts["previous"], counts["current"]
    same = "Same rule on both cuts" if not report["rule_changed"] else (
        f'Included stages · {report["old_stage_count"]} at open, {report["new_stage_count"]} at close')
    if t == "EXPLORATORY":
        status = "No independent roster. Withhold sign-off."
        note = "Use these figures to inspect the map only. Obtain both independent rosters and page counts before review."
        coverage = "Completeness unknown"
    else:
        control = report["pages"]
        coverage = (f'Both rosters match · Pages received {control["previous"]:,} / {control["current"]:,}'
                    ' (opening / closing)')
        note = (f'{report["brought_forward"]:,} carried in · {report["resolved"]:,} resolved · '
                f'{report["open"]:,} still open. ' +
                ("Review the private queues. A balanced bridge does not resolve missing records." if report["open"]
                 else "Review the reporting rule and the final balance in each currency."))
    blocks = "".join(unit_block(unit, row, report) for unit, row in report["by_currency"].items())
    title = "Pipeline correction" if report["correction"] else "Pipeline movement"
    return f"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Weekly Close · {report["current"][:10]} · {t}</title>
<style>{style}</style></head>
<body><main>
<header><b>Weekly Close</b><span>{fiction} &nbsp; / &nbsp; Finance</span></header>
<h1>{title}</h1>
<p class="date">{as_of(report["previous"])} → {as_of(report["current"])}</p>
<div class="status {t}"><b>{t}</b><span>{status}</span></div>
<p>{note}</p>
{overview(report["by_currency"])}
<div class="meta"><div><small>Close date window</small>{report["start"]} through {report["end"]}<br>{same}</div>
<div><small>Population</small>{before:,} opening rows · {after:,} closing rows<br>{coverage}</div></div>
{blocks or "<p>Both files contain zero records. Confirm the intended population before relying on an empty cut.</p>"}
<footer>Amounts are in the currency shown. No conversion or cross-currency total. Gross exposure sums individual
open questions and can include earlier weeks. It is separate from this period’s movement.
This aggregate contains sensitive financial information. A local review records a decision and grants no authority.</footer>
</main></body></html>
"""


def finance(path, data, report):
    path.mkdir(mode=0o700)
    summary = brief(data, report)
    write_json(path / "bridge.json", summary)
    with (path / "close.html").open("x", encoding="utf-8", newline="\n") as f:
        f.write(page(summary))
    return summary
