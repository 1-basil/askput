"""Pure validation functions.

Each function takes the raw text, returns the converted value, and raises
``ValueError`` with a message that can be shown to the user as is.
"""

from __future__ import annotations

import datetime
import math
import re
from pathlib import Path
from typing import Any, Iterable, Sequence, TypeVar
from urllib.parse import urlsplit

T = TypeVar("T")

_EMAIL_ATOM = r"[\w!#$%&'*+/=?^`{|}~-]+"
_EMAIL_LABEL = r"[^\W_](?:[\w-]*[^\W_])?"
_EMAIL = re.compile(
    rf"{_EMAIL_ATOM}(?:\.{_EMAIL_ATOM})*"
    rf"@(?:{_EMAIL_LABEL}\.)+(?:[^\W\d_]{{2,}}|xn--[a-z0-9-]+)",
    re.IGNORECASE,
)


def _check_bounds(value: Any, min_value: Any, max_value: Any) -> None:
    if min_value is not None and value < min_value:
        raise ValueError(f"value must be >= {min_value}")
    if max_value is not None and value > max_value:
        raise ValueError(f"value must be <= {max_value}")


def validate_int(
    value: str, min_value: int | None = None, max_value: int | None = None
) -> int:
    try:
        num = int(value)
    except ValueError:
        raise ValueError("enter a whole number") from None
    _check_bounds(num, min_value, max_value)
    return num


def validate_float(
    value: str, min_value: float | None = None, max_value: float | None = None
) -> float:
    try:
        num = float(value)
    except ValueError:
        raise ValueError("enter a number") from None
    # NaN compares false with everything, so it would pass any bounds check.
    if not math.isfinite(num):
        raise ValueError("enter a finite number")
    _check_bounds(num, min_value, max_value)
    return num


def validate_str(
    value: str, min_len: int | None = None, max_len: int | None = None
) -> str:
    text = value.strip()
    if min_len is not None and len(text) < min_len:
        raise ValueError(f"minimum length is {min_len}")
    if max_len is not None and len(text) > max_len:
        raise ValueError(f"maximum length is {max_len}")
    return text


def validate_email(value: str) -> str:
    text = value.strip()
    if len(text) > 254 or not _EMAIL.fullmatch(text):
        raise ValueError("invalid email format")
    return text


def validate_url(value: str, schemes: Iterable[str] = ("http", "https")) -> str:
    text = value.strip()
    allowed = [s.lower() for s in schemes]
    try:
        parts = urlsplit(text)
        parts.port  # raises ValueError when the port is not a valid number
    except ValueError:
        raise ValueError("invalid URL") from None
    if parts.scheme not in allowed:
        raise ValueError(
            f"URL must start with {' or '.join(f'{s}://' for s in allowed)}"
        )
    if not parts.hostname or re.search(r"\s", text):
        raise ValueError("invalid URL")
    return text


def validate_date(
    value: str,
    fmt: str = "%Y-%m-%d",
    min_value: datetime.date | None = None,
    max_value: datetime.date | None = None,
) -> datetime.date:
    try:
        result = datetime.datetime.strptime(value.strip(), fmt).date()
    except ValueError:
        example = datetime.date(2025, 12, 31).strftime(fmt)
        raise ValueError(f"enter a valid date, like {example}") from None
    if min_value is not None and result < min_value:
        raise ValueError(f"date must be on or after {min_value.strftime(fmt)}")
    if max_value is not None and result > max_value:
        raise ValueError(f"date must be on or before {max_value.strftime(fmt)}")
    return result


def validate_path(
    value: str, must_exist: bool = False, kind: str | None = None
) -> Path:
    if kind not in (None, "file", "dir"):
        raise TypeError("kind must be 'file', 'dir' or None")
    text = value.strip()
    # Terminals and "Copy as path" on Windows wrap paths in quotes.
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":
        text = text[1:-1]
    if not text:
        raise ValueError("enter a path")
    try:
        path = Path(text).expanduser()
        exists = path.exists()
    except (OSError, RuntimeError, ValueError):
        raise ValueError("invalid path") from None
    if must_exist and not exists:
        raise ValueError(f"path does not exist: {path}")
    if exists and kind == "file" and not path.is_file():
        raise ValueError(f"not a file: {path}")
    if exists and kind == "dir" and not path.is_dir():
        raise ValueError(f"not a directory: {path}")
    return path


def validate_confirm(value: str) -> bool:
    v = value.strip().lower()
    if v not in ("y", "yes", "n", "no"):
        raise ValueError("enter y/yes or n/no")
    return v in ("y", "yes")


def validate_choice(value: T, choices: Sequence[T]) -> T:
    if value not in choices:
        raise ValueError(f"choose from {choices}")
    return value


def validate_option(value: str, choices: Sequence[T]) -> T:
    """Pick from a numbered menu by 1-based number or by the option's text."""
    text = value.strip()
    try:
        number = int(text)
    except ValueError:
        number = 0
    if 1 <= number <= len(choices):
        return choices[number - 1]
    # An exact match wins, so options that differ only by case stay reachable.
    for choice in choices:
        if str(choice) == text:
            return choice
    for choice in choices:
        if str(choice).lower() == text.lower():
            return choice
    raise ValueError(f"enter a number from 1 to {len(choices)}, or an option's name")


def validate_pattern(value: str, pattern: str, message: str = "invalid format") -> str:
    if not re.match(pattern, value):
        raise ValueError(message)
    return value


def validate_password_strength(
    value: str, min_len: int = 8, require_symbol: bool = False
) -> str:
    if len(value) < min_len:
        raise ValueError(f"password must be at least {min_len} characters")
    if not re.search(r"[A-Z]", value):
        raise ValueError("password must contain an uppercase letter")
    if not re.search(r"[a-z]", value):
        raise ValueError("password must contain a lowercase letter")
    if not re.search(r"\d", value):
        raise ValueError("password must contain a number")
    if require_symbol and not re.search(r"[^\w\s]|_", value):
        raise ValueError("password must contain a symbol")
    return value
