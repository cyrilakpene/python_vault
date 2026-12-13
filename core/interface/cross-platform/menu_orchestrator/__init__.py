"""Public interface for the menu orchestration, routing, and configuration models module."""

from .controller import menu_controller  # type: ignore[import-not-found]
from .router import menu_router  # type: ignore[import-not-found]
from .models import (
    MenuEntry,  # type: ignore[import-not-found]
    UIConfig,  # type: ignore[import-not-found]
    MenuConfig,  # type: ignore[import-not-found]
    RouterOptions,  # type: ignore[import-not-found]
)

# PUBLIC EXPORTS: STABLE PACKAGE API SURFACE
# Exposes the primary menu controller, persistent router, and configuration dataclass models.
__all__ = [
    "menu_controller",
    "menu_router",
    "MenuEntry",
    "UIConfig",
    "MenuConfig",
    "RouterOptions",
]
