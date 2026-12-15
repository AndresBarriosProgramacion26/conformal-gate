"""conformal-gate: emit/abstain decisions with a conformal guarantee.

The guarantee is marginal over the calibration distribution and assumes
exchangeability with future records; see conformal_gate.core for the
exact statement and its limits.
"""

from .core import Gate, calibrate, conformal_quantile, load_records

__version__ = "0.1.0"
__all__ = ["Gate", "calibrate", "conformal_quantile", "load_records", "__version__"]
