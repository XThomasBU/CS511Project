"""Mechanism 2: termination-sensitive security types.

Volpano and Smith, "Eliminating Covert Flows with Minimum Typings",
Proc. 10th IEEE Computer Security Foundations Workshop (CSFW), 1997.

Mechanism 1 lets a private guard decide whether the program terminates,
so `while x > 0 do skip` and `if x > 0 then abort else skip` leak x through
termination. The paper closes this by typing every loop (and every command
that may fail to terminate normally) as `L cmd` only: its guard must be
public, and since `H cmd ⊆ L cmd` but not the other way, it may not appear
inside a branch on a private guard. In the program-counter presentation,
only the WHILE and ABORT rules change; the rest are mechanism 1's:

    [SKIP]    pc ⊢ skip
    [ABORT]   pc ⊢ abort           if  pc = L
    [ASSIGN]  pc ⊢ x := e          if  label(e) ⊔ pc ⊑ Γ(x)
    [SEQ]     pc ⊢ c1; c2          if  pc ⊢ c1  and  pc ⊢ c2
    [IF]      pc ⊢ if e then c1 else c2
                                   if  pc ⊔ label(e) ⊢ c1  and  pc ⊔ label(e) ⊢ c2
    [WHILE]   pc ⊢ while e do c    if  pc = L  and  label(e) = L  and  L ⊢ c

The price is more false alarms: a loop on a private guard is rejected even
when it always terminates (`while x > 0 do { x := x - 1 }`). Γ still never
changes, so the flow-insensitive false alarms of mechanism 1 remain;
mechanism 3 (Hunt and Sands 2006) addresses those.

Not modelled: the paper also treats partial operations (e.g. division by
zero) as possible non-termination. In our interpreter `/` and `mod` are
total (dividing by zero gives 0), so this does not arise.
"""
from __future__ import annotations

from .lattice import Level, join
from .syntax import Abort, Program, While
from .vsi import Result, VSIChecker


class TerminationChecker(VSIChecker):
    """Mechanism 1 plus the termination rules: overrides only WHILE and ABORT."""

    name = "VS 1997"

    # ---------- commands ----------

    def check_abort(self, c: Abort, pc: Level) -> None:
        if pc != Level.L:
            self.fail(c, "ABORT-pc",
                      f"abort under a {pc} guard: termination depends on "
                      f"private data")

    def check_while(self, c: While, pc: Level) -> None:
        guard = self.label(c.cond)
        if guard != Level.L:
            self.fail(c, "WHILE-guard",
                      f"loop guard is {guard}: termination depends on "
                      f"private data")
        if pc != Level.L:
            self.fail(c, "WHILE-pc",
                      f"loop under a {pc} guard: termination depends on "
                      f"private data")
        # Keep checking the body under the real context so its own
        # violations are still reported once.
        self.check(c.body, join(pc, guard))


def check(program: Program) -> Result:
    return TerminationChecker(program).run()
