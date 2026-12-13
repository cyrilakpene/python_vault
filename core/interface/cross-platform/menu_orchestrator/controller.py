import inspect
from typing import Any, Callable

from .preprocessing import preprocess_options  # type: ignore[import-not-found]
from .schema_builder import build_ui_schema  # type: ignore[import-not-found]
from .dispatcher import dispatch_tokens  # type: ignore[import-not-found]
from .constants import (
    report_status,  # type: ignore[import-not-found]
    LogContext,  # type: ignore[import-not-found]
    user_input,  # type: ignore[import-not-found]
    heuristic_ui_renderer,  # type: ignore[import-not-found]
    context,  # type: ignore[import-not-found]
    log_path,  # type: ignore[import-not-found]
)


# RENDERER ARGUMENT BUILDER & SIGNATURE FILTER
# Prepares renderer keyword arguments from the built UI schema, state, and optional layout overrides,
# filtering keys to match the target renderer function's accepted parameters.
# [>] BUILDING RENDERER ARGUMENTS
def _build_renderer_kwargs(
    renderer: Callable[..., str],
    ui_schema: dict[str, Any],
    state: dict[str, Any] | None,
    template: str | None,
    ui_config: dict[str, Any] | None,
) -> dict[str, Any]:
    """Builds filtered keyword arguments for `renderer` based on its signature."""
    # RENDERER ARGUMENT CONFIGURATION & SIGNATURE INSPECTION
    # Prepares rendering parameters from layout configuration and filters them
    # against the target renderer function's parameter signature.
    renderer_args: dict[str, Any] = {
        "schema": ui_schema,
        "state": state,
        "template": template if template is not None else "{key}: {label}",
    }

    if ui_config:
        for key in ("width", "height", "wrap_text"):
            if key in ui_config and ui_config[key] is not None:
                renderer_args[key] = ui_config[key]

    renderer_sig = inspect.signature(renderer)
    return {k: v for k, v in renderer_args.items() if k in renderer_sig.parameters}


# INGRESS FIELD SPECIFICATION BUILDER
# Constructs the input validation schema dictionary for user_input based on selection mode
# (mnemonic hotkeys vs. numeric range) and single vs. batch selection rules.
# [>] BUILDING INGRESS FIELD SPEC
def _build_ingress_field(
    entries: list[dict[str, Any]],
    prompt_str: str,
    is_mnemonic: bool,
    batch: bool,
) -> dict[str, Any]:
    """Builds the `user_input` field specification for menu selection."""
    # INGRESS FIELD SPECIFICATION & TYPE CASTING
    # Configures input type casting rules, boundary constraints (choices or min/max ranges),
    # and fallback feedback depending on whether mnemonic hotkey or numeric selection mode is active.
    cast_type = (
        ("list_str" if batch else "str")
        if is_mnemonic
        else ("list_int" if batch else "int")
    )

    ingress_field: dict[str, Any] = {
        "key": "selection",
        "label": prompt_str,
        "cast": cast_type,
        "fallback_state": "info",
        "fallback_message": "Invalid selection; keeping current active menu state.",
    }

    if is_mnemonic:
        ingress_field["choices"] = [e["hotkey"] for e in entries]
    else:
        ingress_field["min"] = 1
        ingress_field["max"] = len(entries)

    return ingress_field


# MENU CONTROLLER & UI FLOW ORCHESTRATION ENGINE
# This utility orchestrates interactive menu flows by coordinating option preprocessing,
# UI schema generation, heuristic rendering, validated user ingress collection, and token dispatch routing.
# [>] EXECUTING MENU CONTROLLER ORCHESTRATION
def menu_controller(
    options: dict[str, Callable[..., Any]],
    title: str = "System Orchestrator",
    state: dict[str, Any] | None = None,
    critical: bool = True,
    shorthand: bool = False,
    batch: bool = False,
    template: str | None = None,
    ui_config: dict[str, Any] | None = None,
    allow_back: bool = False,
    renderer: Callable[..., str] = heuristic_ui_renderer,
) -> Any:
    """
    Orchestrates UI flow and functional execution via validated ingress.

    Args:
        options: Dictionary mapping option labels to executable callback handlers.
        title: Title string describing the menu context and UI header message.
        state: Optional state dictionary container for runtime telemetry injection.
        critical: Boolean flag controlling whether user input failure raises a critical error.
        shorthand: Boolean flag enabling multi-column shorthand grid layouts.
        batch: Boolean flag indicating whether multiple option selections are permitted.
        template: Optional custom string template for rendering menu rows.
        ui_config: Optional configuration dictionary containing custom UI layout and spatial rules.
        allow_back: Boolean flag determining whether to inject a backward navigation option.
        renderer: Callable UI rendering engine function (defaults to heuristic_ui_renderer).

    Returns:
        Any: The execution result of the selected option(s), "BACK" if navigating backward, or None if aborted.
    """
    report_status(
        state="info",
        message=f"Starting menu controller session for: {title!r}",
        context=LogContext(
            component="interface.menu_controller",
            log_path=log_path,
            silent=True,
            trace_id="menu_controller",
            actor=context.get("user"),
            payload={"title": title, "options_count": len(options)},
        ),
    )

    # OPTION PREPROCESSING & INGRESS PREPARATION
    # Normalizes option definitions, extracts hotkeys or numeric indices, injects back navigation if permitted,
    # and constructs interactive prompt strings.
    working_options, entries, prompt_str, is_mnemonic = preprocess_options(
        options, title, shorthand, batch, ui_config, allow_back
    )

    if not entries:
        return None

    # UI SCHEMA CONSTRUCTION
    # Builds the structured layout schema and metadata container required by the UI renderer.
    ui_schema, _ = build_ui_schema(
        title, entries, is_mnemonic, shorthand, template, ui_config
    )

    filtered_renderer_args = _build_renderer_kwargs(
        renderer, ui_schema, state, template, ui_config
    )

    # TERMINAL UI RENDERING
    # Evaluates and prints the rendered user interface layout to the terminal console.
    print(renderer(**filtered_renderer_args))

    ingress_field = _build_ingress_field(entries, prompt_str, is_mnemonic, batch)

    # VALIDATED USER INPUT COLLECTION
    # Prompts the operator for selection input, applying validation gates and handling critical aborts.
    ingress_results = user_input(
        schema=[ingress_field],
        silent=True,
        critical=critical,
    )

    if not ingress_results or "selection" not in ingress_results:
        return None

    raw_selection: Any = ingress_results["selection"]

    report_status(
        state="info",
        message=f"Dispatching selected tokens for menu: {title!r}",
        context=LogContext(
            component="interface.menu_controller",
            log_path=log_path,
            silent=True,
            trace_id="menu_controller",
            actor=context.get("user"),
            payload={"raw_selection": str(raw_selection)},
        ),
    )

    # TOKEN DISPATCH & EXECUTION ROUTING
    # Normalizes selected tokens, maps them to functional action vectors, and dispatches execution.
    return dispatch_tokens(
        raw_selection,
        entries,
        working_options,
        is_mnemonic,
        batch,
        state,
    )
