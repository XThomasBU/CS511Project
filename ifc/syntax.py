"""Abstract syntax tree for the While language.

Every node carries the source line it came from, so checkers can report
where a rule was broken.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .lattice import Level


# ---------------- expressions ----------------

@dataclass(frozen=True)
class Expr:
    line: int = field(default=0, compare=False, kw_only=True)


@dataclass(frozen=True)
class Num(Expr):
    value: int


@dataclass(frozen=True)
class Bool(Expr):
    value: bool


@dataclass(frozen=True)
class Var(Expr):
    name: str


@dataclass(frozen=True)
class UnOp(Expr):
    op: str          # "-" or "not"
    arg: Expr


@dataclass(frozen=True)
class BinOp(Expr):
    op: str          # + - * / mod == != < <= > >= and or
    left: Expr
    right: Expr


# ---------------- commands ----------------

@dataclass(frozen=True)
class Cmd:
    line: int = field(default=0, compare=False, kw_only=True)


@dataclass(frozen=True)
class Skip(Cmd):
    pass


@dataclass(frozen=True)
class Abort(Cmd):
    pass


@dataclass(frozen=True)
class Assign(Cmd):
    target: str
    expr: Expr


@dataclass(frozen=True)
class Seq(Cmd):
    first: Cmd
    second: Cmd


@dataclass(frozen=True)
class If(Cmd):
    cond: Expr
    then: Cmd
    els: Cmd


@dataclass(frozen=True)
class While(Cmd):
    cond: Expr
    body: Cmd


# ---------------- programs ----------------

@dataclass
class Program:
    env: dict[str, Level]   # security labels from the `var x : H;` declarations
    body: Cmd


def free_vars(e: Expr) -> set[str]:
    """Variables read by an expression."""
    if isinstance(e, Var):
        return {e.name}
    if isinstance(e, UnOp):
        return free_vars(e.arg)
    if isinstance(e, BinOp):
        return free_vars(e.left) | free_vars(e.right)
    return set()
