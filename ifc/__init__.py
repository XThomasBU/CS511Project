from .lattice import Level
from .parser import parse, parse_file

# Mechanisms, in the order they are added to the project.
from .vsi import VSIChecker
from .vs97 import TerminationChecker
from .hs06 import FlowSensitiveChecker

MECHANISMS = {
    "vsi": VSIChecker,
    "vs97": TerminationChecker,
    "hs06": FlowSensitiveChecker,
    # "nsu":   NSUMonitor,           # 4. Austin & Flanagan 2009
}

__all__ = ["Level", "parse", "parse_file", "MECHANISMS", "VSIChecker",
           "TerminationChecker", "FlowSensitiveChecker"]
