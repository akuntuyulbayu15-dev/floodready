"""FloodReady — offline flood preparedness toolkit for households."""

from .core import (
    Assessment,
    ChecklistItem,
    GoBag,
    assess_flood_risk,
    build_go_bag,
    rain_category,
)

__version__ = "0.1.0"

__all__ = [
    "Assessment",
    "ChecklistItem",
    "GoBag",
    "__version__",
    "assess_flood_risk",
    "build_go_bag",
    "rain_category",
]
