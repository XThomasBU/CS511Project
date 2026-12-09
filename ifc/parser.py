"""Shared front end: source text -> Program.

The grammar lives in grammar.lark and is handled by the Lark parser
generator, so no mechanism parses programs on its own.
"""
from __future__ import annotations

from pathlib import Path

from lark import Lark, Transformer, v_args
from lark.exceptions import UnexpectedInput, VisitError

from .lattice import Level
from .syntax import (Abort, Assign, BinOp, Bool, Cmd, If, Num, Program, Seq,
                     Skip, UnOp, Var, While)

_GRAMMAR = (Path(__file__).parent / "grammar.lark").read_text()
_parser = Lark(_GRAMMAR, parser="lalr", propagate_positions=True)


def _seq(cmds: list[Cmd]) -> Cmd:
    """Right-nested sequence c1; (c2; (... ; cn))."""
    if not cmds:
        return Skip()
    result = cmds[-1]
    for c in reversed(cmds[:-1]):
        result = Seq(c, result, line=c.line)
    return result


@v_args(meta=True)
class _ToAST(Transformer):
    # ---- program structure ----
    def program(self, meta, items):
        env: dict[str, Level] = {}
        body: Cmd = Skip()
        for it in items:
            if isinstance(it, tuple):
                name, level = it
                if name in env:
                    raise SyntaxError(f"variable {name!r} declared twice")
                env[name] = level
            else:
                body = it
        return Program(env, body)

    def decl(self, meta, items):
        name, level = items
        return (str(name), Level[str(level)])

    def stmts(self, meta, items):
        return _seq(items)

    def block(self, meta, items):
        return items[0] if items else Skip(line=meta.line)

    # ---- commands ----
    def skip(self, meta, _):
        return Skip(line=meta.line)

    def abort(self, meta, _):
        return Abort(line=meta.line)

    def assign(self, meta, items):
        name, e = items
        return Assign(str(name), e, line=meta.line)

    def if_(self, meta, items):
        c, t, e = items
        return If(c, t, e, line=meta.line)

    def while_(self, meta, items):
        c, b = items
        return While(c, b, line=meta.line)

    # ---- expressions ----
    def num(self, meta, items):
        return Num(int(items[0]), line=meta.line)

    def true(self, meta, _):
        return Bool(True, line=meta.line)

    def false(self, meta, _):
        return Bool(False, line=meta.line)

    def var(self, meta, items):
        return Var(str(items[0]), line=meta.line)

    def neg(self, meta, items):
        return UnOp("-", items[0], line=meta.line)

    def not_(self, meta, items):
        return UnOp("not", items[0], line=meta.line)

    def arith(self, meta, items):
        l, op, r = items
        return BinOp(str(op), l, r, line=meta.line)

    def cmp(self, meta, items):
        l, op, r = items
        op = "==" if str(op) == "=" else str(op)
        return BinOp(op, l, r, line=meta.line)

    def binop_and(self, meta, items):
        return BinOp("and", items[0], items[1], line=meta.line)

    def binop_or(self, meta, items):
        return BinOp("or", items[0], items[1], line=meta.line)


def parse(source: str) -> Program:
    """Raises SyntaxError for any program that is not well formed."""
    try:
        tree = _parser.parse(source)
    except UnexpectedInput as e:
        raise SyntaxError(
            f"line {e.line}: syntax error\n{e.get_context(source)}") from None
    try:
        prog = _ToAST().transform(tree)
    except VisitError as e:         # Lark wraps errors raised in _ToAST
        raise e.orig_exc from None
    _check_declared(prog)
    return prog


def parse_file(path: str | Path) -> Program:
    return parse(Path(path).read_text())


def _check_declared(prog: Program) -> None:
    """Every variable used must have a security label."""
    from .syntax import free_vars

    def walk(c: Cmd):
        if isinstance(c, Assign):
            names = {c.target} | free_vars(c.expr)
        elif isinstance(c, If):
            names = free_vars(c.cond); walk(c.then); walk(c.els)
        elif isinstance(c, While):
            names = free_vars(c.cond); walk(c.body)
        elif isinstance(c, Seq):
            walk(c.first); walk(c.second); return
        else:
            return
        missing = names - prog.env.keys()
        if missing:
            raise SyntaxError(
                f"line {c.line}: undeclared variable(s) {sorted(missing)}")

    walk(prog.body)
