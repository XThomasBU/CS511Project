# Comparing information-flow enforcement mechanisms

CS511 project. Variables are secret (`H`) or public (`L`). A mechanism should reject
any program where a public variable ends up depending on a secret one. We implemented
four mechanisms from the literature and ran them on the same 14 programs.

## Mechanisms

| Name | Paper | What it does |
|------|-------|--------------|
| `vsi` | Volpano, Smith & Irvine 1996 | Each variable has one fixed level. Rejects any assignment to an L variable that uses a secret, or sits inside an `if`/`while` on a secret. |
| `vs97` | Volpano & Smith 1997 | Same as `vsi`, and also rejects loops and `abort` that depend on a secret. |
| `hs06` | Hunt & Sands 2006 | A variable's level changes with each assignment. Only checks that L variables are L at the end. |
| `nsu` | Austin & Flanagan 2009 | Runs the program and tracks levels as it goes. Stops the run if an L variable is assigned inside an `if`/`while` on a secret. |

The first three read the program text and never run it. `nsu` runs the program, so
the secret variables need starting values. We use 0 and 1: each program is run once
for every combination of 0 and 1 in its secret variables. `nsu` rejects the program if
any of those runs is stopped or ends with a secret in a public variable.

## Run

Python 3.10+.

    pip install -r requirements.txt
    python -m pytest
    python run.py programs/              # every mechanism on every program
    python run.py --summary programs/    # the table below

## Language

    var x : H;  var y : L;
    y := 0;
    if x > 0 then { y := 1 } else { skip };
    while y < 10 do { y := y + 1 };
    abort

## Test programs

Each file in `programs/` starts with the right answer and what each mechanism should say:

    # secure: no   (x=0 vs x=1 -> y differs)
    # expect vsi: reject
    # expect vs97: reject
    # expect hs06: reject
    # expect nsu: reject

The tests check both. `secure` is checked by running the program with different
secrets and seeing if the public variables change.

## Results

`*` = wrong answer (a secure program rejected, or a leak accepted).

| Program | Secure | vsi | vs97 | hs06 | nsu |
|---|---|---|---|---|---|
| `false_alarm_dead_code` | yes | reject * | reject * | reject * | accept |
| `false_alarm_overwrite` | yes | reject * | reject * | accept | accept |
| `false_alarm_reuse` | yes | reject * | reject * | accept | accept |
| `false_alarm_same_branches` | yes | reject * | reject * | reject * | reject * |
| `false_alarm_sensitive_upgrade` | yes | reject * | reject * | accept | reject * |
| `false_alarm_terminating_loop` | yes | accept | reject * | accept | accept |
| `leak_abort` | termination leak | accept * | reject | accept * | accept * |
| `leak_explicit` | no | reject | reject | reject | reject |
| `leak_implicit` | no | reject | reject | reject | reject |
| `leak_implicit_while` | no | reject | reject | reject | reject |
| `leak_loop_carried` | no | reject | reject | reject | reject |
| `leak_termination` | termination leak | accept * | reject | accept * | accept * |
| `secure_high_branch_high_assign` | yes | accept | accept | accept | accept |
| `secure_low_to_high` | yes | accept | accept | accept | accept |
| False alarms (of 8 secure programs) | | 5 | 6 | 2 | 2 |
| Value leaks accepted (of 4) | | 0 | 0 | 0 | 0 |
| Termination leaks accepted (of 2) | | 2 | 0 | 2 | 2 |

A termination leak is when the secret decides whether the program finishes, for example
`while x > 0 do { skip }`.

What the table shows:

- All four catch every normal leak.
- Only `vs97` catches termination leaks. It also has the most false alarms.
- `hs06` and `nsu` have the fewest false alarms, because they accept `y := x; y := 5`,
  where the secret is overwritten.
- `hs06` and `nsu` fail on different programs, and both programs are secure:
  - `if false then { y := x } else { skip }`: the assignment never runs. `nsu` accepts,
    `hs06` rejects.
  - `if x > 0 then { y := 1 } else { skip }; y := 0`: `y` always ends at 0. `hs06`
    accepts, `nsu` stops at `y := 1`.
- All four reject `if x = 0 then { y := 1 } else { y := 1 }`, which is secure. None of
  them look at values.

