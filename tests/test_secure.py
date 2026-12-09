"""Check each program's `# secure: yes|no` header by running it.

Noninterference, tested directly: run the program on every 0/1 input for
the H variables (L variables start at 0) and look at what an attacker sees,
which is the final values of the L variables, or that the run aborted or
never finished.

    secure: yes                          every run looks the same
    secure: no                           two runs look different
    secure: no, termination leak only    the runs that finish look the same,
                                         but not all of them finish

This is independent of the four mechanisms. Like mechanism 4 it only covers
the inputs tried, so it can confirm a leak but not prove security.
"""
import re
from pathlib import Path

import pytest

from ifc import Level, parse_file
from ifc.interp import Aborted, OutOfFuel, run
from ifc.nsu import NSUMonitor

PROGRAMS = sorted((Path(__file__).parent.parent / "programs").glob("*.while"))
SECURE = re.compile(r"#\s*secure\s*:\s*(yes|no)(, termination leak only)?")


def observe(prog, inputs):
    """What the attacker sees of one run."""
    try:
        store = run(prog, inputs)
    except Aborted:
        return "aborted"
    except OutOfFuel:
        return "diverged"
    return tuple((x, store[x]) for x, lvl in prog.env.items() if lvl == Level.L)


@pytest.mark.parametrize("path", PROGRAMS, ids=lambda p: p.stem)
def test_secure_header(path):
    header = SECURE.search(path.read_text())
    assert header, "missing `# secure: yes|no` header"
    secure, termination_only = header.group(1) == "yes", bool(header.group(2))

    prog = parse_file(path)
    seen = {observe(prog, inp) for inp in NSUMonitor(prog).inputs()}
    finished = {o for o in seen if isinstance(o, tuple)}

    if secure:
        assert len(seen) == 1, seen
    elif termination_only:
        assert len(finished) <= 1 and len(seen) > 1, seen
    else:
        assert len(finished) > 1, seen
