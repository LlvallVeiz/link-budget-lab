"""link-budget-lab: satellite communications link-budget calculations."""

from .budget import LinkResult, Losses, compute_link_budget
from .presets import PRESETS, get_preset, list_presets

__version__ = "0.1.0"
__all__ = ["LinkResult", "Losses", "compute_link_budget",
           "PRESETS", "get_preset", "list_presets", "__version__"]
