"""Run one or all mechanisms on While programs.

    python run.py programs/leak_explicit.while
    python run.py programs/            # every .while file in the folder
    python run.py -m vsi programs/
    python run.py --summary programs/  # comparison table
"""
import argparse
import re
from pathlib import Path

from ifc import MECHANISMS, parse_file

SECURE = re.compile(r"#\s*secure\s*:\s*(yes|no)(, termination leak only)?")


def summary(files: list[Path], keys: list[str]) -> None:
    """One row per program, one column per mechanism, checked against the
    program's `# secure:` header. A `*` marks a wrong verdict."""
    rows = []
    false_alarms = dict.fromkeys(keys, 0)   # rejected a secure program
    missed = dict.fromkeys(keys, 0)         # accepted a leak
    missed_term = dict.fromkeys(keys, 0)    # accepted a termination-only leak
    for f in files:
        header = SECURE.search(f.read_text())
        if not header:
            raise SystemExit(f"{f}: missing `# secure: yes|no` header")
        secure, term_only = header.group(1) == "yes", bool(header.group(2))
        prog = load(f)
        row = [f.stem, "yes" if secure else "no (term.)" if term_only else "no"]
        for key in keys:
            accepted = MECHANISMS[key](prog).run().accepted
            if accepted == secure:
                row.append("accept" if accepted else "reject")
            else:
                row.append("accept *" if accepted else "reject *")
                counts = false_alarms if secure else missed_term if term_only else missed
                counts[key] += 1
        rows.append(row)

    rows.append(["false alarms", ""] + [str(false_alarms[k]) for k in keys])
    rows.append(["missed leaks", ""] + [str(missed[k]) for k in keys])
    rows.append(["missed termination leaks", ""] + [str(missed_term[k]) for k in keys])
    rows.insert(0, ["program", "secure"] + keys)

    widths = [max(len(r[i]) for r in rows) for i in range(len(rows[0]))]
    for i, r in enumerate(rows):
        if i in (1, len(rows) - 3):
            print("  ".join("-" * w for w in widths))
        print("  ".join(cell.ljust(w) for cell, w in zip(r, widths)).rstrip())
    print("\n* = wrong verdict: a secure program rejected, or a leak accepted")


def load(f: Path):
    try:
        return parse_file(f)
    except SyntaxError as e:
        raise SystemExit(f"{f}: {e}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+", type=Path)
    ap.add_argument("-m", "--mechanism", choices=MECHANISMS, action="append",
                    help="mechanism to run (default: all)")
    ap.add_argument("--summary", action="store_true",
                    help="print a comparison table instead of each verdict")
    args = ap.parse_args()

    files: list[Path] = []
    for p in args.paths:
        files += sorted(p.glob("*.while")) if p.is_dir() else [p]

    if args.summary:
        summary(files, args.mechanism or list(MECHANISMS))
        return

    for f in files:
        print(f"== {f.name}")
        prog = load(f)
        for key in args.mechanism or MECHANISMS:
            print(MECHANISMS[key](prog).run())
        print()


if __name__ == "__main__":
    main()
