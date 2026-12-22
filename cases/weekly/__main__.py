"""Print a private meeting note or a machine-readable definition bridge."""
from argparse import ArgumentParser
import csv
import json
from pathlib import Path
import sqlite3
import sys

from .bridge import audit, HOME, note

p = ArgumentParser(description=__doc__)
p.add_argument("--folder",type=Path, default=HOME/"fixture")
p.add_argument("--filtered",action="store_true",help="Use the deliberately incomplete prior export")
p.add_argument("--json",action="store_true")
p.add_argument("--out",type=Path,help="Create a new private UTF-8 note or JSON file")
args = p.parse_args()
try:
    receipt = audit(args.folder, filtered=args.filtered)
    report = json.dumps(receipt,indent=2,sort_keys=True) if args.json else note(receipt)
    if args.out:
        with args.out.open("x",encoding="utf-8",newline="\n") as out:
            out.write(report+"\n")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(report)
except (OSError, csv.Error, ValueError, RecursionError, sqlite3.Error):
    p.error("Invalid weekly case or failed control. Inspect the contract locally.")
raise SystemExit(3 if receipt["result"]["status"] == "BLOCKED" else 0)
