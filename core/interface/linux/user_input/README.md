# `user_input` Package Reference

`user_input()` is a schema-driven terminal input collector for Linux CLI applications. It validates and casts
values, enforces boundaries, supports interactive selection grids and password prompts, and reports collection
status through the package status-reporter infrastructure.

## Importing

```python
from interface.user_input import (
    user_input,
    verify_password,
    UserCancelError,
    MaxRetriesExceededError,
)
```

## Function signature

```python
def user_input(
    schema: list[dict[str, Any]],
    silent: bool = False,
    critical: bool = False,
) -> dict[str, Any]:
```

- `schema`: a list of field dictionaries.
- `silent`: suppresses the normal session-start and progress status output.
- `critical`: makes every field critical unless that field overrides `critical`.

`silent` and `critical` are function-level defaults. Each field can set `"critical": True` or `False` to override
the function-level value.

## Field schema

Every field may contain the following keys:

| Key | Description |
| --- | --- |
| `key` | Output dictionary key. Defaults to `"unknown"`. |
| `label` | Prompt label. Defaults to `key`. |
| `cast` | Value converter. Defaults to `"str"`. |
| `input` | Prompt strategy: `"default"`, `"password"`, or `"select"`. |
| `default` | Used when input is empty and as the non-critical cast-failure fallback. |
| `critical` | Overrides the function-level critical mode for this field. |
| `min` | Minimum number, string length, or collection length. |
| `max` | Maximum number, string length, or collection length. |
| `choices` | Allowed values. Dictionary choices are displayed and compared by their `"name"` value. |
| `allow_other` | When `"Other"` is selected, prompts for custom text and removes `choices` for that custom cast. |
| `fallback_state` | Status state used with `fallback_message` for non-critical failures. |
| `fallback_message` | Custom status message used after a non-critical failure fallback. |

Additional caster-specific keys are passed dynamically by inspecting the caster function signature.

## Cast types

| `cast` | Result |
| --- | --- |
| `"str"` | `str` |
| `"int"` | `int` |
| `"float"` | `float` |
| `"bool"` | `True`/`False` from yes/no, true/false, y/n, 1/0, or t/f |
| `"list_str"` | `list[str]` from comma-separated or list-like text |
| `"list_int"` | `list[int]` from comma-separated integers |
| `"list_float"` | `list[float]` from comma-separated floats |
| `"tuple_str"` | `tuple[str, ...]` |
| `"tuple_int"` | `tuple[int, ...]`; one value becomes `(0, value)` |
| `"tuple_float"` | `tuple[float, ...]`; one value becomes `(0.0, value)` |
| `"path"` | Absolute, expanded, quote-cleaned filesystem path |
| `"timestamp"` | Integer seconds from `HH:MM:SS`, `MM:SS`, or a scalar |
| `"password"` | Password policy result or PBKDF2 hash |

Integer and float list parsers support sparse positional overlays over a list default. For example, if the
default is `[10, 20, 30]`, entering `, 25` leaves the first and last values unchanged.

### Collection examples

```python
{"key": "tags", "cast": "list_str", "default": ["python", "cli"]}
{"key": "ids", "cast": "list_int", "default": [1, 2, 3]}
{"key": "weights", "cast": "list_float", "default": [0.25, 0.75]}
{"key": "slice", "cast": "tuple_int", "default": (0, 100)}
{"key": "time_range", "cast": "tuple_float", "default": (0.0, 10.0)}
{"key": "names", "cast": "tuple_str", "default": ("Ada", "Grace")}
```

## Input strategies

### Default input

`"default"` reads a stripped line from `input()`.

```python
{
    "key": "name",
    "label": "Name",
    "cast": "str",
    "input": "default",
    "default": "guest",
}
```

### Password input

`"password"` uses `getpass` to hide terminal input.

New passwords default to a minimum length of 8 and require uppercase, numeric, and special characters unless
their corresponding options are disabled.

```python
{
    "key": "password",
    "label": "New password",
    "cast": "password",
    "input": "password",
    "is_new": True,
    "min_len": 12,
    "require_uppercase": True,
    "require_number": True,
    "require_special": True,
    "store_hash": True,
}
```

Supported password keys:

- `min_len`
- `is_new`
- `attempt`
- `max_retries`
- `require_uppercase`
- `require_number`
- `require_special`
- `store_hash`
- `verifier`

When `is_new=False`, `verifier` may validate an existing password. It is called with the entered password and
must return `True` or `False`. Authentication failures count toward `max_retries`.

For stored credentials, `verify_password(stored_hash, candidate_password)` verifies a password against the
`salt:hash` format produced with `store_hash=True`. `hash_password()` is available directly from
`core/interface/linux/user_input/security.py`, but is not currently exported from the package `__init__.py`.

### Interactive select input

`"select"` creates a Linux terminal grid. Navigate with arrow keys or WASD and press Enter to confirm.

```python
{
    "key": "environment",
    "label": "Environment",
    "cast": "str",
    "input": "select",
    "choices": ["development", "staging", "production", "Other"],
    "allow_other": True,
    "cols": 2,
    "default": "development",
}
```

`cols` controls grid columns and defaults to 2 for `select_option()`.

Choices may also be dictionaries containing `"name"` with the default text input strategy; boundary validation
unwraps the `"name"` value before checking membership. For `input="select"`, use scalar choice values for
reliable rendering and returned values.

## Path validation

The `"path"` caster supports the following options:

- `is_file=True` requires a regular file instead of a directory.
- `extensions` accepts one extension or an iterable of extensions.

Extensions are case-insensitive and may include or omit a leading dot:

```python
{
    "key": "video",
    "label": "Video file",
    "cast": "path",
    "is_file": True,
    "extensions": ["mkv", ".mp4", "AVI"],
}
```

The path is expanded with `expanduser()`, quote characters and outer whitespace are removed, and the result is
converted to an absolute path. Missing paths, directories when `is_file=True`, and disallowed extensions raise
`ValueError`.

## Boundary validation

After casting, `min`, `max`, and `choices` are validated:

```python
{
    "key": "age",
    "cast": "int",
    "min": 18,
    "max": 99,
}

{
    "key": "name",
    "cast": "str",
    "min": 2,
    "max": 50,
}

{
    "key": "roles",
    "cast": "list_str",
    "min": 1,
    "max": 3,
    "choices": ["admin", "editor", "viewer"],
}
```

- For numbers, `min` and `max` are numeric bounds.
- For strings, they are character-length bounds.
- For lists and tuples, they are collection-length bounds.
- `choices` accepts scalars or dict entries containing `"name"`.
- Booleans are not allowed to match numeric `0`/`1` choice entries.

## Runtime behavior

On a valid input, the field is stored under `key` in the returned dictionary.

### Critical fields

A critical field retries when it is:

- Empty and has no applicable empty default.
- Unable to cast.
- Unable to pass boundary or choice validation.
- A password that exceeds password policy or verification limits.

Password fields are always handled as strict fields.

### Non-critical failures

For a non-critical field with a cast or validation failure:

- An explicit `default` is returned.
- If no default exists, list types return `[]` and all other types return `None`.
- `fallback_message` and `fallback_state` can customize status reporting.

### Special results

- Invalid schema shape: `schema` must be a `list`; the schema initializer reports the structural mismatch.
- Password retry exhaustion: the returned dictionary contains `"__status__": "MAX_RETRIES_EXCEEDED"`.
- `Ctrl+C` or EOF: `_fetch_raw_input()` raises `UserCancelError`.
- Unsupported `cast` or `input` values raise `ValueError` during schema initialization.

## Exceptions

```python
from interface.user_input import (
    UserCancelError,
    MaxRetriesExceededError,
)
```

- `UserCancelError` inherits directly from `BaseException`; catch it explicitly.
- `MaxRetriesExceededError` inherits from `ValueError`.
