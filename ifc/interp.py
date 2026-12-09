"""Interpreter for the While language.

Runs a program on a store (variable -> value). Variables not given an
input start at 0. Mechanism 4 (nsu.py) is this interpreter plus labels.

Two ways a run can end without a final store:

    Aborted     the program executed `abort`
    OutOfFuel   the program ran more than `fuel` loop iterations; we treat
                this as non-termination

`/` and `mod` are total: dividing by zero gives 0. That keeps mechanism 2's
assumption that only loops and abort affect termination.
"""
from __future__ import annotations

import operator

from .syntax import (Abort, Assign, BinOp, Bool, Cmd, Expr, If, Num, Program,
                     Seq, Skip, UnOp, Var, While)

Store = dict[str, int]


class Aborted(Exception):
    pass


class OutOfFuel(Exception):
    pass


_OPS = {
    "+": operator.add, "-": operator.sub, "*": operator.mul,
    "/": lambda a, b: a // b if b else 0,
    "mod": lambda a, b: a % b if b else 0,
    "==": operator.eq, "!=": operator.ne,
    "<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge,
    "and": lambda a, b: bool(a and b),
    "or": lambda a, b: bool(a or b),
}


def eval_expr(e: Expr, store: Store):
    if isinstance(e, (Num, Bool)):
        return e.value
    if isinstance(e, Var):
        return store[e.name]
    if isinstance(e, UnOp):
        v = eval_expr(e.arg, store)
        return -v if e.op == "-" else not v
    if isinstance(e, BinOp):
        return _OPS[e.op](eval_expr(e.left, store), eval_expr(e.right, store))
    raise TypeError(f"unknown expression {e!r}")


class Interpreter:
    """Walks the syntax tree once, one method per construct."""

    def __init__(self, program: Program, inputs: Store | None = None,
                 fuel: int = 10_000):
        self.program = program
        self.store: Store = {x: 0 for x in program.env} | (inputs or {})
        self.fuel = fuel

    # ---------- entry point ----------

    def run(self) -> Store:
        self.exec(self.program.body)
        return self.store

    def eval(self, e: Expr):
        return eval_expr(e, self.store)

    def tick(self) -> None:
        """Called once per loop iteration."""
        self.fuel -= 1
        if self.fuel < 0:
            raise OutOfFuel()

    # ---------- commands ----------

    def exec(self, c: Cmd) -> None:
        if isinstance(c, Skip):
            self.exec_skip(c)
        elif isinstance(c, Abort):
            self.exec_abort(c)
        elif isinstance(c, Assign):
            self.exec_assign(c)
        elif isinstance(c, Seq):
            self.exec_seq(c)
        elif isinstance(c, If):
            self.exec_if(c)
        elif isinstance(c, While):
            self.exec_while(c)
        else:
            raise TypeError(f"unknown command {c!r}")

    def exec_skip(self, c: Skip) -> None:
        pass

    def exec_abort(self, c: Abort) -> None:
        raise Aborted(f"line {c.line}: abort")

    def exec_assign(self, c: Assign) -> None:
        self.store[c.target] = self.eval(c.expr)

    def exec_seq(self, c: Seq) -> None:
        self.exec(c.first)
        self.exec(c.second)

    def exec_if(self, c: If) -> None:
        self.exec(c.then if self.eval(c.cond) else c.els)

    def exec_while(self, c: While) -> None:
        while self.eval(c.cond):
            self.tick()
            self.exec(c.body)


def run(program: Program, inputs: Store | None = None) -> Store:
    return Interpreter(program, inputs).run()
