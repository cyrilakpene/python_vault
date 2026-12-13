import os
from typing import Any, cast
from collections.abc import Iterable


# EXTENSION NORMALIZATION & SUFFIX STANDARDIZATION ENGINE
# Converts single extension strings or iterable collections into a normalized set of
# lowercase, dot-prefixed suffixes (e.g., '.mkv', '.mp4') so file-type checks remain
# consistent regardless of casing, surrounding whitespace, or leading dot presence.
def _normalize_extensions(
    extensions: str | Iterable[str] | None,
) -> set[str]:
    """
    Normalizes allowed extension definitions into dot-prefixed lowercase strings.

    Args:
        extensions: A single extension string, an iterable of extension strings, or None.

    Returns:
        set[str]: A set of standardized extensions prefixed with '.' in lowercase.
    """
    # UNCONSTRAINED EXTENSION FALLBACK
    # When no extensions are specified, return an empty set so path validation
    # treats all suffixes as permitted.
    if extensions is None:
        return set()

    # INPUT SHAPE NORMALIZATION
    # Treat a bare string as a single-element list rather than iterating over its
    # individual characters, and materialize any other iterable into a list.
    raw_items: list[str] = (
        [extensions] if isinstance(extensions, str) else list(extensions)
    )

    # TOKEN SANITIZATION & DOT-PREFIX ENFORCEMENT
    # Strips whitespace, lowercases tokens, skips blanks, and prepends '.' when
    # omitted so suffixes align with os.path.splitext() output.
    normalized: set[str] = set()
    for item in raw_items:
        cleaned = str(item).strip().lower()
        if not cleaned:
            continue
        if not cleaned.startswith("."):
            cleaned = f".{cleaned}"
        normalized.add(cleaned)

    # NORMALIZED SUFFIX SET RETURN
    # Yields deduplicated, lookup-ready extension strings for suffix checks.
    return normalized


# BOOLEAN TYPE PARSING & TRUTH-VALUE NORMALIZATION ENGINE
# Transforms raw string input into a boolean state by evaluating normalized input against
# predefined affirmative and negative string token sets, handling standard CLI and
# configuration variations while rejecting unrecognized inputs.
def parse_bool(v: Any) -> bool:
    """
    Parses a string input into a boolean state.

    Args:
        v: Raw inbound string input representing a truth value.

    Returns:
        bool: True if the normalized input matches an accepted affirmative token, or False if it matches an accepted negative token.

    Raises:
        ValueError: If the normalized input does not match any recognized affirmative or negative token.
    """
    if isinstance(v, bool):
        return v

    if v is None:
        raise ValueError(
            f"Invalid boolean value: {v!r}. Expected yes/no or true/false."
        )

    # STRING NORMALIZATION & TOKEN MEMBERSHIP CHECK
    # Converts input to lowercase and strips outer whitespace, then evaluates membership
    # against recognized truth tokens ("y", "yes", "true", "1", "t") and falsy tokens
    # ("n", "no", "false", "0", "f") to resolve the boolean state or raise a ValueError.
    normalized = str(v).lower().strip()
    if normalized in ("y", "yes", "true", "1", "t"):
        return True
    if normalized in ("n", "no", "false", "0", "f"):
        return False
    raise ValueError(f"Invalid boolean value: {v!r}. Expected yes/no or true/false.")


# FILESYSTEM SANITATION & BOUNDARY VALIDATION ENGINE
# This validation firewall normalizes inbound file paths, verifies physical existence
# on the host system, and enforces optional file-type and extension constraints.
# By stripping drag-and-drop shell formatting and validating suffixes before
# downstream ingestion, it prevents runtime IO and format errors.
def validate_path(
    v: Any,
    is_file: bool = False,
    extensions: str | Iterable[str] | None = None,
) -> str:
    """
    SANITY GATE: FILESYSTEM INTEGRITY CHECK

    This utility sanitizes inbound string data and verifies that it
    corresponds to a valid object on the host filesystem, optionally
    enforcing regular-file type and allowed file extensions. It acts as a
    'Pre-Flight' check to prevent downstream IOErrors and invalid formats.

    Args:
        v: Raw string path input from environment or user prompt.
        is_file: Flag enforcing that the target path must resolve to a valid regular file.
        extensions: Optional extension string or iterable of allowed extensions (e.g., 'mkv' or ['mkv', 'mp4']).

    Returns:
        str: The fully sanitized, OS-compliant absolute path string.

    Raises:
        ValueError: If the path does not exist, fails the file-type assertion, or has a disallowed extension.
    """
    if v is None:
        raise ValueError("System path cannot be None.")

    raw_path = (
        os.fsdecode(cast(os.PathLike[str] | os.PathLike[bytes], v))
        if isinstance(v, os.PathLike)
        else str(v)
    )

    # SHELL-SYNTAX DE-FUSER
    # Users often drag-and-drop files into the terminal, which can inject
    # surrounding quotes or trailing whitespace. We strip these to normalize
    # the string into a clean OS-compliant path.
    clean_path: str = os.path.abspath(
        os.path.expanduser(raw_path.replace('"', "").replace("'", "").strip())
    )

    if not clean_path:
        raise ValueError("System path cannot be empty.")

    # EXISTENCE VERIFICATION: THE INTEGRITY FIREWALL
    # Before passing the path to a binary, we verify its presence.
    if not os.path.exists(clean_path):
        raise ValueError(f"System path not found: {clean_path!r}")

    # TYPE VERIFICATION: FILE-SPECIFIC ENFORCEMENT
    # If is_file is True, we enforce that the path points to a file,
    # preventing folders from slipping through to file-only downstream tools.
    if is_file and not os.path.isfile(clean_path):
        raise ValueError(f"Path exists but is not a valid file: {clean_path!r}")

    # EXTENSION VERIFICATION: SUFFIX ALLOWLIST GUARD
    # Runs after existence and regular-file checks so missing paths and directories
    # report accurate filesystem errors first, then rejects disallowed file suffixes.
    allowed_exts = _normalize_extensions(extensions)
    if allowed_exts:
        _, ext = os.path.splitext(clean_path)
        actual_ext = ext.lower()
        if actual_ext not in allowed_exts:
            allowed_display = ", ".join(sorted(allowed_exts))
            found_display = actual_ext if actual_ext else "<none>"
            raise ValueError(
                f"Invalid file extension {found_display!r} for {clean_path!r}. "
                f"Allowed extensions: [{allowed_display}]"
            )

    # SANITIZED PATH RETURN
    # Yields verified path string once existence, type, and extension constraints pass.
    return clean_path


# TEMPORAL CONVERSION & TIME PARSING ENGINE
# This transformation utility normalizes formatted temporal strings (HH:MM:SS, MM:SS, or raw scalar
# seconds) into total integer seconds. By applying positional multiplier arithmetic and wrapping parsing
# errors in a silent failsafe, it guarantees uniform input formats for media seeking and time-offset logic.
def parse_time_to_seconds(v: Any) -> int:
    """
    TEMPORAL NORMALIZATION: TIME STRING TO INTEGER MAPPING

    This utility standardizes various time formats (HH:MM:SS, MM:SS, or
    raw seconds) into a uniform integer representing total seconds.
    This is critical for seeking or duration logic in media processing.

    Args:
        v: Raw inbound time string formatted as HH:MM:SS, MM:SS, or raw numeric seconds.

    Returns:
        int: The resolved total time duration expressed as integer seconds, or 0 if malformed.
    """
    if v is None or isinstance(v, bool):
        return 0

    if isinstance(v, (int, float)):
        return int(v)

    try:
        raw_str = str(v).strip()
        if not raw_str:
            return 0

        # [>] SEGMENTATION
        # We split the input string by colons and parse each segment
        # to prepare for positional math while allowing fractional seconds.
        if ":" in raw_str:
            parts = [float(p.strip()) for p in raw_str.split(":")]

            # DIMENSIONAL CALCULATION
            # Based on the number of segments found, we apply the
            # appropriate multiplier to resolve the total magnitude.
            if len(parts) == 3:
                # Format: HH:MM:SS
                return int(parts[0] * 3600 + parts[1] * 60 + parts[2])

            if len(parts) == 2:
                # Format: MM:SS
                return int(parts[0] * 60 + parts[1])

            return 0

        # [>] FALLBACK: RAW SECONDS
        # If no colons are present, we parse the string as a numeric
        # value and convert to integer seconds.
        return int(float(raw_str))

    except (ValueError, IndexError, OverflowError):
        # SILENT FAILSAFE: If the string is malformed or the indices
        # don't align with expectations, we return 0. This ensures
        # downstream math operations (like additions) don't crash.
        return 0
