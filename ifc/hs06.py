"""Mechanism 3: flow-sensitive security types.

Hunt and Sands, "On Flow-Sensitive Security Types",
Proc. 33rd ACM Symposium on Principles of Programming Languages (POPL), 2006.

Mechanisms 1 and 2 give each variable one level for the whole program, so
`y := x; y := 5` is rejected even though the secret is gone by the end.
Here the typing environment Γ changes as the program runs: a judgment

    pc ⊢ Γ {c} Γ'

says that, started with levels Γ under context pc, c ends with levels Γ'.
The declarations give the initial Γ₀. The rules:

    [SKIP]    pc ⊢ Γ {skip} Γ
    [ABORT]   pc ⊢ Γ {abort} Γ
    [ASSIGN]  pc ⊢ Γ {x := e} Γ[x ↦ pc ⊔ Γ(e)]
    [SEQ]     pc ⊢ Γ {c1; c2} Γ''  if  pc ⊢ Γ {c1} Γ'  and  pc ⊢ Γ' {c2} Γ''
    [IF]      pc ⊢ Γ {if e then c1 else c2} Γ1 ⊔ Γ2
                         if  pc ⊔ Γ(e) ⊢ Γ {c1} Γ1  and  pc ⊔ Γ(e) ⊢ Γ {c2} Γ2
    [WHILE]   pc ⊢ Γ {while e do c} Γ'
                         if  Γ ⊑ Γ'  and  pc ⊔ Γ'(e) ⊢ Γ' {c} Γ''  and  Γ'' ⊑ Γ'

No rule can fail: every program has a typing. The policy is checked once,
at the end: the program is accepted if every variable declared L ends at L
(Γ_final(x) ⊑ Γ₀(x)), i.e. nothing private reaches a public output.

The loop invariant Γ' is the least fixed point, found by starting from Γ
and joining in the body's output until nothing changes (the lattice is
finite, so this stops).

Like mechanism 1 this is termination-insensitive (loops and abort on
private guards are allowed). It still rejects programs whose secure
behaviour depends on values, not just flows: `if x = 0 then y := 1 else
y := 1` makes y H. The paper also shows that the flow-sensitive system
accepts exactly the programs the flow-insensitive one accepts after
renaming variables apart, so it removes false alarms caused only by reuse.
"""
from __future__ import annotations

from .lattice import Level, join, leq
from .syntax import (Abort, Assign, Cmd, Expr, If, Program, Seq, Skip, While,
                     free_vars)
from .vsi import Result, Violation

# Γ: each variable's current level, with the line that gave it that level
# (0 = its declaration), so a rejection can point at the cause.
Env = dict[str, tuple[Level, int]]


class FlowSensitiveChecker:
    """Walks the syntax tree threading Γ through, then checks the final Γ."""

    name = "HS 2006"

    def __init__(self, program: Program):
        self.env = program.env          # declared levels: Γ₀ and the policy
        self.program = program

    # ---------- entry point ----------

    def run(self) -> Result:
        start: Env = {x: (lvl, 0) for x, lvl in self.env.items()}
        final = self.check(self.program.body, Level.L, start)
        violations = []
        for x, declared in self.env.items():
            level, line = final[x]
            if not leq(level, declared):
                violations.append(Violation(
                    line, "FINAL",
                    f"{declared} variable {x!r} ends holding {level} data, "
                    f"last raised here"))
        return Result(self.name, sorted(violations, key=lambda v: v.line))

    # ---------- environments ----------

    def label(self, e: Expr, g: Env) -> Level:
        """Γ(e): the join of the current levels of the variables e reads."""
        return join(*(g[x][0] for x in free_vars(e)))

    @staticmethod
    def join_env(g1: Env, g2: Env) -> Env:
        """Γ1 ⊔ Γ2, pointwise; keep the line of the side that is higher."""
        return {x: g1[x] if g1[x][0] >= g2[x][0] else g2[x] for x in g1}

    @staticmethod
    def same_levels(g1: Env, g2: Env) -> bool:
        return all(g1[x][0] == g2[x][0] for x in g1)

    # ---------- commands ----------

    def check(self, c: Cmd, pc: Level, g: Env) -> Env:
        if isinstance(c, Skip):
            return self.check_skip(c, pc, g)
        if isinstance(c, Abort):
            return self.check_abort(c, pc, g)
        if isinstance(c, Assign):
            return self.check_assign(c, pc, g)
        if isinstance(c, Seq):
            return self.check_seq(c, pc, g)
        if isinstance(c, If):
            return self.check_if(c, pc, g)
        if isinstance(c, While):
            return self.check_while(c, pc, g)
        raise TypeError(f"unknown command {c!r}")

    def check_skip(self, c: Skip, pc: Level, g: Env) -> Env:
        return g

    def check_abort(self, c: Abort, pc: Level, g: Env) -> Env:
        return g    # termination-insensitive

    def check_assign(self, c: Assign, pc: Level, g: Env) -> Env:
        return {**g, c.target: (join(pc, self.label(c.expr, g)), c.line)}

    def check_seq(self, c: Seq, pc: Level, g: Env) -> Env:
        return self.check(c.second, pc, self.check(c.first, pc, g))

    def check_if(self, c: If, pc: Level, g: Env) -> Env:
        inner = join(pc, self.label(c.cond, g))
        return self.join_env(self.check(c.then, inner, g),
                             self.check(c.els, inner, g))

    def check_while(self, c: While, pc: Level, g: Env) -> Env:
        inv = g
        while True:
            out = self.check(c.body, join(pc, self.label(c.cond, inv)), inv)
            nxt = self.join_env(inv, out)
            if self.same_levels(nxt, inv):
                return inv
            inv = nxt


def check(program: Program) -> Result:
    return FlowSensitiveChecker(program).run()
