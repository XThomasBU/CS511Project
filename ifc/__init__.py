from .lattice import Level
from .parser import parse, parse_file

# Mechanisms, in the order they are added to the project.
from .vsi import VSIChecker

MECHANISMS = {
    "vsi": VSIChecker,
    # "vs97":  TerminationChecker,   # 2. Volpano & Smith 1997
    # "hs06":  FlowSensitiveChecker, # 3. Hunt & Sands 2006
    # "nsu":   NSUMonitor,           # 4. Austin & Flanagan 2009
}

__all__ = ["Level", "parse", "parse_file", "MECHANISMS", "VSIChecker"]
