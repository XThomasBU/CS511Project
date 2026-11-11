"""Run one or all mechanisms on While programs.

    python run.py programs/explicit_leak.while
    python run.py programs/            # every .while file in the folder
    python run.py -m vsi programs/
"""
import argparse
from pathlib import Path

from ifc import MECHANISMS, parse_file


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+", type=Path)
    ap.add_argument("-m", "--mechanism", choices=MECHANISMS, action="append",
                    help="mechanism to run (default: all)")
    args = ap.parse_args()

    files: list[Path] = []
    for p in args.paths:
        files += sorted(p.glob("*.while")) if p.is_dir() else [p]

    for f in files:
        print(f"== {f.name}")
        prog = parse_file(f)
        for key in args.mechanism or MECHANISMS:
            print(MECHANISMS[key](prog).run())
        print()


if __name__ == "__main__":
    main()
