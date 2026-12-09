import pytest

from ifc import Level, parse
from ifc.syntax import Assign, BinOp, If, Num, Seq, Skip, Var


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


def test_arithmetic_precedence():
    p = parse("var y : L; y := 1 + 2 * 3")
    assert p.body.expr == BinOp("+", Num(1), BinOp("*", Num(2), Num(3)))


def test_empty_block_is_skip():
    p = parse("var y : L; if y > 0 then { } else { }")
    assert p.body.then == Skip() and p.body.els == Skip()


def test_comments_and_trailing_semicolon():
    p = parse("# header\nvar y : L;\ny := 1;  # set y\n")
    assert p.body == Assign("y", Num(1))


@pytest.mark.parametrize("source", [
    "var y : L; y := ",                 # incomplete statement
    "var y : L; if y > 0 then { skip }",    # if without else
    "var x : H; var x : L; x := 1",     # declared twice
    "var while : L; while := 1",        # keyword as a name
])
def test_bad_programs_raise_syntax_error(source):
    with pytest.raises(SyntaxError):
        parse(source)
