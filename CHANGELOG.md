# Changelog

## 0.2.0 - 2026-12-25

### Added

- `ask.date`, `ask.url` and `ask.path`.
- `ask.multi_choice` for picking several items from a menu.
- `default=` returns a value when the answer is blank. `default=None` makes a prompt optional.
- `attempts=` raises `TooManyAttemptsError` after that many invalid answers.
- `validate=` runs your own check on the converted value.
- `confirm=True` on `password` and `password_strong` asks for the password twice.
- `require_symbol=True` on `password_strong`.
- `min_items` and `max_items` on `multi`.
- `choice` accepts the option's text as well as its number.
- Type hints, and the `py.typed` marker the package already claimed to have.

### Fixed

- `timed` now stops waiting when time runs out in a terminal. Before, it blocked until Enter was pressed.
- `float` accepted `nan`, which passed any `min` and `max`. `nan` and `inf` are now rejected.
- `email` rejected `+` addresses such as `user+tag@example.com`, and accepted malformed ones such as `..@..com`.
- `email` ignores surrounding spaces.
- `choice` with no options, and limits where the minimum is above the maximum, raise `ValueError` instead of prompting forever.
- Invalid numbers show "enter a whole number" instead of Python's internal error text.
- `pyproject.toml` named a readme file that did not exist on case-sensitive systems, so builds failed there.

### Changed

- Python 3.9 or newer is required. Python 3.8 users can stay on 0.1.5.
