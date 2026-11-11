"""Mechanism 1: flow-insensitive security types.

Volpano, Smith and Irvine, "A Sound Type System for Secure Flow Analysis",
Journal of Computer Security 4(2-3), 1996.

The paper types commands as `τ cmd` (every variable assigned in the command
is at level τ or above). We use the equivalent program-counter presentation:
`pc` is the join of the guards of the enclosing if/while commands, and

    [SKIP]    pc ⊢ skip
    [ABORT]   pc ⊢ abort
    [ASSIGN]  pc ⊢ x := e          if  label(e) ⊔ pc ⊑ Γ(x)
    [SEQ]     pc ⊢ c1; c2          if  pc ⊢ c1  and  pc ⊢ c2
    [IF]      pc ⊢ if e then c1 else c2
                                   if  pc ⊔ label(e) ⊢ c1  and  pc ⊔ label(e) ⊢ c2
    [WHILE]   pc ⊢ while e do c    if  pc ⊔ label(e) ⊢ c

Γ never changes (flow-insensitive). The system is termination-insensitive:
loops on private guards are allowed, so `while x > 0 do skip` leaks through
whether the program terminates. Mechanism 2 (Volpano and Smith 1997)
closes that leak by overriding `check_while` and `check_abort`.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .lattice import Level, join, leq
from .syntax import (Abort, Assign, Cmd, Expr, If, Program, Seq, Skip, While,
                     free_vars)


@dataclass
class Violation:
    line: int
    rule: str
    message: str

    def __str__(self) -> str:
        return f"line {self.line}: [{self.rule}] {self.message}"


@dataclass
class Result:
    mechanism: str
    violations: list[Violation] = field(default_factory=list)

    @property
    def accepted(self) -> bool:
        return not self.violations

    def __str__(self) -> str:
        if self.accepted:
            return f"{self.mechanism}: ACCEPT"
        return f"{self.mechanism}: REJECT\n" + "\n".join(
            f"  {v}" for v in self.violations)


class VSIChecker:
    """Walks the syntax tree once, one rule per construct.

    All violations are collected rather than stopping at the first one.
    """

    name = "VSI 1996"

    def __init__(self, program: Program):
        self.env = program.env
        self.program = program
        self.violations: list[Violation] = []

    # ---------- entry point ----------

    def run(self) -> Result:
        self.violations = []
        self.check(self.program.body, Level.L)
        return Result(self.name, list(self.violations))

    def fail(self, cmd: Cmd, rule: str, message: str) -> None:
        self.violations.append(Violation(cmd.line, rule, message))

    # ---------- expressions ----------

    def label(self, e: Expr) -> Level:
        """H if e reads a private variable, L otherwise."""
        return join(*(self.env[x] for x in free_vars(e)))

    # ---------- commands ----------

    def check(self, c: Cmd, pc: Level) -> None:
        if isinstance(c, Skip):
            self.check_skip(c, pc)
        elif isinstance(c, Abort):
            self.check_abort(c, pc)
        elif isinstance(c, Assign):
            self.check_assign(c, pc)
        elif isinstance(c, Seq):
            self.check_seq(c, pc)
        elif isinstance(c, If):
            self.check_if(c, pc)
        elif isinstance(c, While):
            self.check_while(c, pc)
        else:
            raise TypeError(f"unknown command {c!r}")

    def check_skip(self, c: Skip, pc: Level) -> None:
        pass

    def check_abort(self, c: Abort, pc: Level) -> None:
        pass    # termination-insensitive: abort is allowed anywhere

    def check_assign(self, c: Assign, pc: Level) -> None:
        lx, le = self.env[c.target], self.label(c.expr)
        if not leq(le, lx):
            self.fail(c, "ASSIGN-explicit",
                      f"{le} expression assigned to {lx} variable {c.target!r}")
        if not leq(pc, lx):
            self.fail(c, "ASSIGN-implicit",
                      f"assignment to {lx} variable {c.target!r} "
                      f"under a {pc} guard")

    def check_seq(self, c: Seq, pc: Level) -> None:
        self.check(c.first, pc)
        self.check(c.second, pc)

    def check_if(self, c: If, pc: Level) -> None:
        inner = join(pc, self.label(c.cond))
        self.check(c.then, inner)
        self.check(c.els, inner)

    def check_while(self, c: While, pc: Level) -> None:
        self.check(c.body, join(pc, self.label(c.cond)))


def check(program: Program) -> Result:
    return VSIChecker(program).run()
