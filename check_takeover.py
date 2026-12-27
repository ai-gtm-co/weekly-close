"""Run the fictional close drill from a fresh working directory and challenge its gates."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import takeover


def check(directory):
    with TemporaryDirectory() as tmp:
        def run(*args, code=0, source=directory):
            process = subprocess.run([sys.executable, "-I", "-B", "-S", ROOT / "takeover.py",
                                      "--quarter-dir", source, *args], cwd=tmp,
                                     capture_output=True, timeout=30)
            assert process.returncode == code and not process.stderr, process.stderr
            result = json.loads(process.stdout)
            assert result["authority"] == "none" and result["external_actions"] == 0
            return result

        briefing = run("--briefing")
        assert "findings" not in briefing
        report = run()
        assert report == run() and report["state"] == "REVIEW"
        assert report["counts"] == {"verified": 22, "inconclusive": 2, "failed": 0}
        assert report["experimental"] == ["operator-readiness", "support-transfer"]
        assert report["human_timings"] is None and report["human_completion"] is None
        first = report["first_exception"]
        assert first["age_days"] == 21 and first["source"] == "W04/R-17/missing-page/page-2"
        assert first["owner"] == "controller" and first["seller"] == "seller-a"
        for key, ages in (("W12", [28, 28, 21, 7]), ("W13", [35, 35, 28, 14])):
            close = report["final_closes"][key]
            assert close["state"] == "HOLD" and [t["age_days"] for t in close["work"]] == ages
            assert [t["owner"] for t in close["work"]] == [
                "renewal-desk", "pricing-desk", "renewal-desk", "queue-manager"]
        for case, features in (("lost-page", ["reconciliation"]), ("seller-leak", ["seller-export"]),
                               ("lost-notice", ["handoff", "carry-forward"])):
            failed = run("--case", case, code=3)
            assert failed["state"] == "HOLD" and failed["counts"]["failed"] == len(features)
            assert failed["experimental"] == sorted(report["experimental"] + features)
            assert (failed["page_closure"] == "HOLD") == (case == "lost-page")
            assert all(r["owner"] and r["requirement"] and r["source"] for r in failed["findings"])

        # Challenge independent controls without modifying the pinned source.
        _, summaries = takeover.sources(directory)
        cuts = briefing["cuts"]
        cuts["W07"]["controller"]["reconciliation"]["USD"]["observed_minor"] = 0
        cuts["W13"]["seller-a"]["rows"][0]["marketing"] = "unknown"
        cuts["W12"]["manager"]["work"][1]["owner"] = "seller-a"
        altered = takeover.assess(briefing, summaries)
        assert {"reconciliation", "seller-export", "carry-forward"} <= set(altered["experimental"])
        assert altered["state"] == altered["page_closure"] == "HOLD"
        assert not list(Path(tmp).iterdir())
        for name in ("manifest.json", "register.json"):
            (Path(tmp) / name).write_bytes((directory / name).read_bytes())
        for name in ("manifest.json", "register.json"):
            path = Path(tmp) / name
            original = path.read_bytes()
            path.write_bytes(original + b" ")
            assert run(source=tmp, code=2)["state"] == "INVALID"
            path.write_bytes(original)
        assert run(source=tmp) == report
    print("Verified handoff, final two closes, three injected failures and both source pins.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quarter-dir", type=Path, default=ROOT.parent / "revenue-skills/examples/quarter")
    check(parser.parse_args().quarter_dir.resolve())
