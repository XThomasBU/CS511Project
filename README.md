# Comparing information-flow enforcement mechanisms

One While language, one parser, one benchmark, several mechanisms added one at a time.

| # | Mechanism | Kind | Status |
|---|-----------|------|--------|
| 1 | Volpano, Smith & Irvine 1996 — flow-insensitive types | static | `ifc/vsi.py` |
| 2 | Volpano & Smith 1997 — termination rules | static | `ifc/vs97.py` |
| 3 | Hunt & Sands 2006 — flow-sensitive types | static | `ifc/hs06.py` |
| 4 | Austin & Flanagan 2009 — no-sensitive-upgrade monitor | dynamic | `ifc/nsu.py` |

## Setup (Python 3.10+)

    pip install -r requirements.txt
    python -m pytest            # run the benchmark against every mechanism
    python run.py programs/     # print each mechanism's verdict per program

## Layout

    ifc/grammar.lark   While grammar (Lark parser generator)
    ifc/parser.py      source -> AST, checks every variable is declared
    ifc/syntax.py      AST nodes (each carries its line number)
    ifc/lattice.py     L ⊑ H, join
    ifc/vsi.py         mechanism 1
    ifc/vs97.py        mechanism 2
    ifc/hs06.py        mechanism 3
    ifc/interp.py      interpreter (used by mechanism 4)
    ifc/nsu.py         mechanism 4
    programs/*.while   benchmark
    tests/             parser + interpreter tests, benchmark runner

## Language

    var x : H;  var y : L;          # declarations: H = private, L = public
    y := 0;
    if x > 0 then { y := 1 } else { skip };
    while y < 10 do { y := y + 1 };
    abort

## Benchmark files

Each program starts with a header the test runner reads:

    # secure: no   (x=0 vs x=1 -> y differs)
    # expect vsi: reject

When a mechanism is added, register it in `ifc/__init__.py` (`MECHANISMS`) and add one
`# expect <key>: accept|reject` line per program. Programs where mechanisms disagree are
the interesting ones for the comparison.
