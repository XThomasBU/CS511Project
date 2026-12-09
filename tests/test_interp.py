import pytest

from ifc import parse
from ifc.interp import Aborted, OutOfFuel, run


def test_arithmetic_and_loop():
    p = parse("var i : L; var s : L; while i < 4 do { i := i + 1; s := s + i * 2 }")
    assert run(p) == {"i": 4, "s": 20}


def test_inputs_and_branch():
    p = parse("var x : H; var y : L; if x mod 2 = 0 then { y := 1 } else { y := 2 }")
    assert run(p, {"x": 3})["y"] == 2
    assert run(p, {"x": 4})["y"] == 1


def test_division_by_zero_is_total():
    p = parse("var y : L; y := 7 / 0 + 7 mod 0")
    assert run(p) == {"y": 0}


def test_abort_and_divergence():
    with pytest.raises(Aborted):
        run(parse("abort"))
    with pytest.raises(OutOfFuel):
        run(parse("while true do { skip }"))
