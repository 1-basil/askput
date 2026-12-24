from __future__ import annotations

import builtins
import datetime
import getpass
from pathlib import Path
from typing import Any, Callable, Iterable, TypeVar

from ._timed import read_line
from .validators import (
    validate_confirm,
    validate_date,
    validate_email,
    validate_float,
    validate_int,
    validate_option,
    validate_password_strength,
    validate_path,
    validate_pattern,
    validate_str,
    validate_url,
)

T = TypeVar("T")
D = TypeVar("D")

# Marks "no default given", because None is itself a useful default.
_MISSING: Any = object()


class TooManyAttemptsError(Exception):
    """Raised when ``attempts`` invalid answers have been given."""


def _check_limits(low: Any, high: Any, low_name: str, high_name: str) -> None:
    # No answer could satisfy these, so the prompt would repeat forever.
    if low is not None and high is not None and low > high:
        raise ValueError(f"{low_name} must not be greater than {high_name}")


def _check_count(items: list[T], min_items: int | None, max_items: int | None) -> None:
    if min_items is not None and len(items) < min_items:
        raise ValueError(f"enter at least {min_items}")
    if max_items is not None and len(items) > max_items:
        raise ValueError(f"enter at most {max_items}")


def _label(prompt: str, default: Any) -> str:
    if default is _MISSING:
        return prompt
    if default is None:
        return f"{prompt} (optional)"
    if isinstance(default, (list, tuple)):
        default = ", ".join(str(item) for item in default)
    return f"{prompt} [{default}]"


def _print_menu(prompt: str, options: list[Any]) -> None:
    if not options:
        raise ValueError("choices must not be empty")
    print(f"{prompt}:")
    for i, option in enumerate(options, 1):
        print(f"  {i}. {option}")


# Methods such as ``int`` and ``float`` hide the built-in types inside the class
# body, so annotations there use ``builtins.int`` and friends.
class Ask:
    """Console prompts that repeat until the answer is valid.

    Most methods share these keyword options:

    ``default``
        Returned when the answer is blank. ``None`` makes the prompt optional.
    ``attempts``
        Raise ``TooManyAttemptsError`` after this many invalid answers.
    ``validate``
        Extra check, called with the converted value. Reject it by raising
        ``ValueError`` (the message is shown) or by returning ``False``.
    """

    def _loop(self, fn: Callable[[], T], attempts: builtins.int | None = None) -> T:
        if attempts is not None and attempts < 1:
            raise ValueError("attempts must be at least 1")
        failed = 0
        while True:
            try:
                return fn()
            except ValueError as e:
                print(f"Error: {e}")
                failed += 1
                if attempts is not None and failed >= attempts:
                    raise TooManyAttemptsError(
                        f"no valid answer after {attempts} attempt(s)"
                    ) from e

    def _ask(
        self,
        prompt: str,
        parse: Callable[[str], T],
        default: D,
        attempts: builtins.int | None,
        validate: Callable[[T], Any] | None,
    ) -> T | D:
        def once() -> T | D:
            raw = input(f"{prompt}: ")
            if default is not _MISSING and not raw.strip():
                return default
            value = parse(raw)
            if validate is not None and validate(value) is False:
                raise ValueError("invalid value")
            return value

        return self._loop(once, attempts)

    def int(
        self,
        prompt: str,
        min: builtins.int | None = None,
        max: builtins.int | None = None,
        *,
        default: D = _MISSING,
        attempts: builtins.int | None = None,
        validate: Callable[[builtins.int], Any] | None = None,
    ) -> builtins.int | D:
        """Ask for a whole number."""
        _check_limits(min, max, "min", "max")
        return self._ask(
            _label(prompt, default),
            lambda raw: validate_int(raw, min, max),
            default,
            attempts,
            validate,
        )

    def float(
        self,
        prompt: str,
        min: builtins.float | None = None,
        max: builtins.float | None = None,
        *,
        default: D = _MISSING,
        attempts: builtins.int | None = None,
        validate: Callable[[builtins.float], Any] | None = None,
    ) -> builtins.float | D:
        """Ask for a finite number."""
        _check_limits(min, max, "min", "max")
        return self._ask(
            _label(prompt, default),
            lambda raw: validate_float(raw, min, max),
            default,
            attempts,
            validate,
        )

    def string(
        self,
        prompt: str,
        min_len: builtins.int | None = None,
        max_len: builtins.int | None = None,
        *,
        default: D = _MISSING,
        attempts: builtins.int | None = None,
        validate: Callable[[str], Any] | None = None,
    ) -> str | D:
        """Ask for text. Surrounding whitespace is removed."""
        _check_limits(min_len, max_len, "min_len", "max_len")
        return self._ask(
            _label(prompt, default),
            lambda raw: validate_str(raw, min_len, max_len),
            default,
            attempts,
            validate,
        )

    def email(
        self,
        prompt: str,
        *,
        default: D = _MISSING,
        attempts: builtins.int | None = None,
        validate: Callable[[str], Any] | None = None,
    ) -> str | D:
        """Ask for an email address."""
        return self._ask(
            _label(prompt, default), validate_email, default, attempts, validate
        )

    def url(
        self,
        prompt: str,
        schemes: Iterable[str] = ("http", "https"),
        *,
        default: D = _MISSING,
        attempts: builtins.int | None = None,
        validate: Callable[[str], Any] | None = None,
    ) -> str | D:
        """Ask for a URL that uses one of ``schemes``."""
        allowed = tuple(schemes)
        return self._ask(
            _label(prompt, default),
            lambda raw: validate_url(raw, allowed),
            default,
            attempts,
            validate,
        )

    def date(
        self,
        prompt: str,
        fmt: str = "%Y-%m-%d",
        min: datetime.date | None = None,
        max: datetime.date | None = None,
        *,
        default: D = _MISSING,
        attempts: builtins.int | None = None,
        validate: Callable[[datetime.date], Any] | None = None,
    ) -> datetime.date | D:
        """Ask for a date written in the ``strptime`` format ``fmt``."""
        _check_limits(min, max, "min", "max")
        shown: Any = default
        if isinstance(default, datetime.date):
            shown = default.strftime(fmt)
        return self._ask(
            _label(prompt, shown),
            lambda raw: validate_date(raw, fmt, min, max),
            default,
            attempts,
            validate,
        )

    def path(
        self,
        prompt: str,
        must_exist: bool = False,
        kind: str | None = None,
        *,
        default: D = _MISSING,
        attempts: builtins.int | None = None,
        validate: Callable[[Path], Any] | None = None,
    ) -> Path | D:
        """Ask for a file system path. ``~`` is expanded.

        ``kind`` is ``"file"`` or ``"dir"``; an existing path of the other kind
        is rejected.
        """
        return self._ask(
            _label(prompt, default),
            lambda raw: validate_path(raw, must_exist, kind),
            default,
            attempts,
            validate,
        )

    def password(
        self,
        prompt: str,
        *,
        confirm: bool = False,
        attempts: builtins.int | None = None,
    ) -> str:
        """Ask for a password without showing it.

        With ``confirm=True`` it must be typed twice.
        """
        return self._password(prompt, lambda value: value, confirm, attempts)

    def password_strong(
        self,
        prompt: str,
        min_len: builtins.int = 8,
        *,
        require_symbol: bool = False,
        confirm: bool = False,
        attempts: builtins.int | None = None,
    ) -> str:
        """Ask for a password with upper and lower case letters and a number."""
        return self._password(
            prompt,
            lambda value: validate_password_strength(value, min_len, require_symbol),
            confirm,
            attempts,
        )

    def _password(
        self,
        prompt: str,
        check: Callable[[str], str],
        confirm: bool,
        attempts: builtins.int | None,
    ) -> str:
        def once() -> str:
            value = check(getpass.getpass(f"{prompt}: "))
            if confirm and getpass.getpass(f"{prompt} (again): ") != value:
                raise ValueError("passwords do not match")
            return value

        return self._loop(once, attempts)

    def confirm(
        self,
        prompt: str,
        *,
        default: D = _MISSING,
        attempts: builtins.int | None = None,
    ) -> bool | D:
        """Ask a yes/no question."""
        hint = "y/n"
        if default is True:
            hint = "Y/n"
        elif default is False:
            hint = "y/N"
        return self._ask(
            f"{prompt} ({hint})", validate_confirm, default, attempts, None
        )

    def confirm_phrase(
        self, prompt: str, phrase: str, *, attempts: builtins.int | None = None
    ) -> bool:
        """Repeat until ``phrase`` is typed exactly."""

        def once() -> bool:
            if input(f"{prompt} (type '{phrase}'): ") != phrase:
                raise ValueError("phrase mismatch")
            return True

        return self._loop(once, attempts)

    def choice(
        self,
        prompt: str,
        choices: Iterable[T],
        *,
        default: D = _MISSING,
        attempts: builtins.int | None = None,
    ) -> T | D:
        """Show a numbered menu and return the chosen item.

        The answer can be the item's number or its text, in any case.
        """
        options = list(choices)
        if default is not _MISSING and default is not None and default not in options:
            raise ValueError("default must be one of the choices")
        _print_menu(prompt, options)
        return self._ask(
            _label("Select option", default),
            lambda raw: validate_option(raw, options),
            default,
            attempts,
            None,
        )

    def multi_choice(
        self,
        prompt: str,
        choices: Iterable[T],
        min_items: builtins.int | None = None,
        max_items: builtins.int | None = None,
        *,
        default: D = _MISSING,
        attempts: builtins.int | None = None,
    ) -> list[T] | D:
        """Show a numbered menu and return every chosen item, without repeats."""
        options = list(choices)
        _check_limits(min_items, max_items, "min_items", "max_items")
        if min_items is not None and min_items > len(options):
            raise ValueError("min_items must not exceed the number of choices")
        _print_menu(prompt, options)

        def parse(raw: str) -> list[T]:
            picked: list[T] = []
            for part in raw.split(","):
                if part.strip():
                    option = validate_option(part, options)
                    if option not in picked:
                        picked.append(option)
            _check_count(picked, min_items, max_items)
            return picked

        return self._ask(
            _label("Select options (sep: ',')", default),
            parse,
            default,
            attempts,
            None,
        )

    def pattern(
        self,
        prompt: str,
        regex: str,
        message: str = "invalid format",
        *,
        default: D = _MISSING,
        attempts: builtins.int | None = None,
        validate: Callable[[str], Any] | None = None,
    ) -> str | D:
        """Ask for text that matches ``regex`` from its start.

        End the pattern with ``$`` to match the whole answer.
        """
        return self._ask(
            _label(prompt, default),
            lambda raw: validate_pattern(raw, regex, message),
            default,
            attempts,
            validate,
        )

    def multi(
        self,
        prompt: str,
        separator: str = ",",
        min_items: builtins.int | None = None,
        max_items: builtins.int | None = None,
        *,
        default: D = _MISSING,
        attempts: builtins.int | None = None,
        validate: Callable[[list[str]], Any] | None = None,
    ) -> list[str] | D:
        """Ask for several values on one line. Blank values are dropped."""
        _check_limits(min_items, max_items, "min_items", "max_items")

        def parse(raw: str) -> list[str]:
            items = [v.strip() for v in raw.split(separator) if v.strip()]
            _check_count(items, min_items, max_items)
            return items

        return self._ask(
            _label(f"{prompt} (sep: '{separator}')", default),
            parse,
            default,
            attempts,
            validate,
        )

    def timed(
        self, prompt: str, timeout: builtins.float = 5, *, default: D = _MISSING
    ) -> str | D:
        """Ask for text, allowing ``timeout`` seconds.

        When time runs out, return ``default`` if given, otherwise raise
        ``TimeoutError``. A blank answer also returns ``default``.
        """
        print(f"{_label(prompt, default)} (you have {timeout}s)")
        try:
            value = read_line("> ", timeout)
        except TimeoutError:
            if default is _MISSING:
                raise
            return default
        if default is not _MISSING and not value.strip():
            return default
        return value


ask = Ask()
