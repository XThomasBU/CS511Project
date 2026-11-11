import pytest

from ifc import Level, parse
from ifc.syntax import Assign, BinOp, If, Seq, Var


def test_declarations_and_sequence():
    p = parse("var x : H; var y : L; x := y; y := 1")
    assert p.env == {"x": Level.H, "y": Level.L}
    assert isinstance(p.body, Seq)
    assert p.body.first == Assign("x", Var("y"))


def test_if_and_precedence():
    p = parse("var x : H; var y : L;\nif x mod 2 = 0 then { y := 1 } else { y := 0 }")
    assert isinstance(p.body, If)
    assert p.body.line == 2
    cond = p.body.cond
    assert isinstance(cond, BinOp) and cond.op == "=="
    assert cond.left.op == "mod"


def test_undeclared_variable_rejected():
    with pytest.raises(SyntaxError):
        parse("var y : L; y := z")
