"""The two-point security lattice L ⊑ H."""
from enum import IntEnum


class Level(IntEnum):
    L = 0   # public: the attacker can see it
    H = 1   # private: holds a secret

    def __str__(self) -> str:
        return self.name


def leq(a: Level, b: Level) -> bool:
    """a ⊑ b: information may flow from a to b."""
    return a <= b


def join(*levels: Level) -> Level:
    """Least upper bound; the join of nothing is L."""
    return max(levels, default=Level.L)
