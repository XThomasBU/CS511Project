"""Run every mechanism on every benchmark program and compare with the
`# expect <mechanism>: accept|reject` lines in the program's header.

Adding a mechanism = registering it in ifc.MECHANISMS and adding one
`# expect` line to each program.
"""
import re
from pathlib import Path

import pytest

from ifc import MECHANISMS, parse_file

PROGRAMS = sorted((Path(__file__).parent.parent / "programs").glob("*.while"))
EXPECT = re.compile(r"#\s*expect\s+(\w+)\s*:\s*(accept|reject)")


def cases():
    for path in PROGRAMS:
        for mech, verdict in EXPECT.findall(path.read_text()):
            if mech in MECHANISMS:
                yield pytest.param(path, mech, verdict == "accept",
                                   id=f"{mech}-{path.stem}")


@pytest.mark.parametrize("path", PROGRAMS, ids=lambda p: p.stem)
def test_header_complete(path):
    """Exactly one `# expect` line per registered mechanism, so a missing
    or misspelled line fails here instead of being skipped below."""
    keys = [mech for mech, _ in EXPECT.findall(path.read_text())]
    assert sorted(keys) == sorted(MECHANISMS)


@pytest.mark.parametrize("path, mech, expected", list(cases()))
def test_verdict(path, mech, expected):
    result = MECHANISMS[mech](parse_file(path)).run()
    assert result.accepted == expected, str(result)
