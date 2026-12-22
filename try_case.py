"""Reproduce one decision, an unsafe input and its repair with local fictional data."""
import json
from pathlib import Path
from shutil import copytree
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent


def need(ok, message):
    if not ok:
        raise ValueError(message)


def call(entry, *args, code=0):
    cmd = [sys.executable, "-I", "-B", "-S"]
    if entry.endswith(".py"):
        cmd.append(entry)
    else:
        cmd.extend(["-c", "import runpy,sys;sys.path.insert(0,'.');"
                    "runpy.run_module(sys.argv.pop(1),run_name='__main__',alter_sys=True)", entry])
    step = subprocess.run([*cmd, *map(str, args)], cwd=ROOT, stdin=subprocess.DEVNULL,
                          capture_output=True, timeout=45)
    need(step.returncode == code, f"Check the {entry} example. Expected exit {code}, got {step.returncode}.")
    result = json.loads(step.stdout)
    for row in result if isinstance(result, list) else [result]:
        need(row.get("external_actions", 0) == 0 and row.get("authority", "none") == "none", "Unexpected scope")
    return result


def output(facts, *lines):
    facts["effectCount"] = 0
    print(json.dumps(facts, sort_keys=True) if "--json" in sys.argv else "\n".join(lines))


first, second, correction = call("cases.weekly.close", "--demo", "--json")
usd = first["by_currency"]["USD"]
issue, = first["open"]
carried, = second["open"]
need(usd["headline"] == 592299 == usd["movement_old"] + usd["definition_current"]
     and usd["movement_old"] == 412299 and usd["residual"] == 0, "Movement")
need(issue["currency"] == "EUR" and issue["exposure_minor"] == 7519 and issue["deal"] == "E-9"
     and (issue["id"], issue["due"]) == (carried["id"], carried["due"])
     and carried["owner"] == "territory-ops", "Handoff")
need(correction["restatement_delta"]["USD"] == -10000 and second["signoff"]
     and not correction["signoff"], "Keep signed edition")

with TemporaryDirectory() as work:
    tmp = Path(work)
    cut = copytree(ROOT / "cases/weekly/weeks/first", tmp / "cut")
    args = ("--folder", cut, "--db", tmp / "book.sqlite", "--json")
    control = cut / "control.json"
    intact = control.read_bytes()
    missing = json.loads(intact)
    missing["current"].update(complete=False, pages_received=0)
    control.write_text(json.dumps(missing), "utf8")
    stopped = call("cases.weekly.close", *args, code=4)
    need(stopped["state"] == "UNVERIFIED" and not (tmp / "book.sqlite").exists(), "Missing page")
    control.write_bytes(intact)
    repaired = call("cases.weekly.close", *args, code=3)
    need(repaired["fingerprint"] == first["fingerprint"]
         and repaired["state"] == "HOLD", "Original decision changed")

output({"unit":"USD cents", "movement":usd["movement_old"], "definition":usd["definition_current"],
        "headline":usd["headline"], "flows":usd["flows"], "heldEUR":issue["exposure_minor"],
        "originalOwner":issue["owner"], "nextOwner":carried["owner"], "due":issue["due"],
        "revision":correction["restatement_delta"]["USD"], "missingPage":stopped["state"],
        "complete":repaired["state"]},
       "Reported +$5,922.99 = $4,122.99 at the original definition plus $1,800 from the rule change.",
       "E-9 · EUR 75.19 · transferred to territory-ops with its original deadline.",
       "The later correction is -$100. It does not replace the signed figures.",
       "Incomplete export stopped before storage. Restoring the page reproduces the original hold.")
