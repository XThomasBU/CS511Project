"""Mechanism 4: the no-sensitive-upgrade (NSU) monitor.

Austin and Flanagan, "Efficient Purely-Dynamic Information Flow Analysis",
Proc. ACM Workshop on Programming Languages and Analysis for Security
(PLAS), 2009.

Mechanisms 1-3 look at the program text. This one runs the program and
watches a single execution. Every variable carries a label next to its
value (starting at its declared level), and `pc` is the join of the labels
of the guards the run is currently inside:

    [ASSIGN]  x := e      stop the run unless  pc ⊑ label(x);
                          otherwise label(x) becomes pc ⊔ label(e)
    [IF]      run the taken branch under  pc ⊔ label(e)
    [WHILE]   run each iteration under    pc ⊔ label(e)

Like mechanism 3, labels change as the program runs, so `y := x; y := 5`
is fine. Unlike mechanism 3, the monitor only sees the branch that was
taken. Simply raising y to H in `if x > 0 then { y := 1 } else { skip }`
would leak: when x = 0 the branch does not run and y stays visibly L. So
the ASSIGN rule refuses to raise an L variable under an H pc (a "sensitive
upgrade") and stops the run instead.

At the end of a run the policy is the same as mechanism 3's: a variable
declared L must not hold an H label.

A monitor judges one run, not the program. To give one verdict per program
we run it on every combination of 0/1 for the H variables (L variables
start at 0) and reject if any run is stopped or ends badly. A verdict is
therefore only about those inputs.

Like mechanisms 1 and 3 this is termination-insensitive: a run that aborts
or loops forever shows nothing and is not a violation, and being stopped by
the monitor is one more way of not terminating.
"""
from __future__ import annotations

from itertools import product

from .interp import Aborted, Interpreter, OutOfFuel, Store
from .lattice import Level, join, leq
from .syntax import Assign, Expr, If, Program, While, free_vars
from .vsi import Result, Violation


class Stopped(Exception):
    """The monitor halted the run."""

    def __init__(self, violation: Violation):
        self.violation = violation


class MonitoredRun(Interpreter):
    """The interpreter plus labels: overrides only ASSIGN, IF and WHILE."""

    def __init__(self, program: Program, inputs: Store | None = None):
        super().__init__(program, inputs)
        self.labels: dict[str, Level] = dict(program.env)
        self.lines: dict[str, int] = {}     # where each label was last set
        self.pc = Level.L

    def label(self, e: Expr) -> Level:
        """The join of the current labels of the variables e reads."""
        return join(*(self.labels[x] for x in free_vars(e)))

    # ---------- commands ----------

    def exec_assign(self, c: Assign) -> None:
        lx = self.labels[c.target]
        if not leq(self.pc, lx):
            raise Stopped(Violation(
                c.line, "NSU",
                f"assignment to {lx}-labelled variable {c.target!r} "
                f"under a {self.pc} guard"))
        self.labels[c.target] = join(self.pc, self.label(c.expr))
        self.lines[c.target] = c.line
        super().exec_assign(c)

    def exec_if(self, c: If) -> None:
        outer = self.pc
        self.pc = join(outer, self.label(c.cond))
        super().exec_if(c)
        self.pc = outer

    def exec_while(self, c: While) -> None:
        outer = self.pc
        while True:
            self.pc = join(outer, self.label(c.cond))   # guard label can change
            if not self.eval(c.cond):
                break
            self.tick()
            self.exec(c.body)
        self.pc = outer


class NSUMonitor:
    """Runs the monitor on every 0/1 input for the H variables."""

    name = "NSU 2009"

    def __init__(self, program: Program):
        self.env = program.env
        self.program = program

    def inputs(self) -> list[Store]:
        high = [x for x, lvl in self.env.items() if lvl == Level.H]
        return [dict(zip(high, vals)) for vals in product((0, 1), repeat=len(high))]

    def run(self) -> Result:
        found: dict[tuple[int, str], Violation] = {}   # one per (line, rule)
        for inp in self.inputs():
            for v in self.run_once(inp):
                where = ", ".join(f"{x}={n}" for x, n in inp.items())
                v.message += f" (input {where})"
                found.setdefault((v.line, v.rule), v)
        return Result(self.name, sorted(found.values(), key=lambda v: v.line))

    def run_once(self, inputs: Store) -> list[Violation]:
        run = MonitoredRun(self.program, inputs)
        try:
            run.run()
        except Stopped as stop:
            return [stop.violation]
        except (Aborted, OutOfFuel):
            return []       # no final store to observe
        return [Violation(run.lines.get(x, 0), "FINAL",
                          f"{declared} variable {x!r} ends holding "
                          f"{run.labels[x]} data, last raised here")
                for x, declared in self.env.items()
                if not leq(run.labels[x], declared)]


def check(program: Program) -> Result:
    return NSUMonitor(program).run()
