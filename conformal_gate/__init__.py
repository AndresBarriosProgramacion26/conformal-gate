"""conformal-gate: emit/abstain decisions with a conformal guarantee.

The guarantee is marginal over the calibration distribution and assumes
exchangeability with future records; see conformal_gate.core for the
exact statement and its limits.
"""

from .core import DEFAULT_SWEEP_ALPHAS, Gate, calibrate, conformal_quantile, load_records, sweep_alphas

__version__ = "0.10.0"
__all__ = [
    "DEFAULT_SWEEP_ALPHAS",
    "Gate",
    "calibrate",
    "conformal_quantile",
    "load_records",
    "sweep_alphas",
    "__version__",
]
