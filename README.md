# Comparing information-flow enforcement mechanisms

CS511 project. Variables are secret (`H`) or public (`L`). A mechanism should reject
any program where a public variable ends up depending on a secret one. We implemented
four mechanisms from the literature for a small While language and ran them on the same
14 test programs to compare their answers.

## Mechanisms

| Name | Paper | What it does |
|------|-------|--------------|
| `vsi` | Volpano, Smith and Irvine. "A Sound Type System for Secure Flow Analysis." Journal of Computer Security 4(2-3), 1996. | Each variable has one fixed level. Rejects any assignment to an L variable that uses a secret, or sits inside an `if`/`while` on a secret. |
| `vs97` | Volpano and Smith. "Eliminating Covert Flows with Minimum Typings." CSFW 1997. | Same as `vsi`, and also rejects loops and `abort` that depend on a secret. |
| `hs06` | Hunt and Sands. "On Flow-Sensitive Security Types." POPL 2006. | A variable's level changes with each assignment. Only checks that L variables are L at the end. |
| `nsu` | Austin and Flanagan. "Efficient Purely-Dynamic Information Flow Analysis." PLAS 2009. | Runs the program and tracks levels as it goes. Stops the run if an L variable is assigned inside an `if`/`while` on a secret. |

The code for each is in `ifc/<name>.py`. The first three read the program text. `nsu`
runs the program, with each secret set to 0 and to 1.

## Run

Python 3.10+.

    pip install -r requirements.txt
    python -m pytest
    python run.py programs/              # every mechanism on every program
    python run.py --summary programs/    # the table below

## Results

`*` = wrong answer (a secure program rejected, or a leak accepted). A termination leak
is when the secret decides whether the program finishes.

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

- All four catch every normal leak.
- Only `vs97` catches termination leaks. It also has the most false alarms.
- `hs06` and `nsu` have the fewest false alarms, but on different programs.
