# askput

[![Tests](https://github.com/1-basil/askput/actions/workflows/tests.yml/badge.svg)](https://github.com/1-basil/askput/actions/workflows/tests.yml)

**askput** is a small Python library for safe, validated console input. It asks, checks the answer, and asks again until the answer is valid, so you don't have to write the `try / except` loop yourself.

It has no dependencies and works on Python 3.9 and newer.

## Installation

```bash
pip install askput
```

Each version is also on the [releases page](https://github.com/1-basil/askput/releases).

## Quick start

```python
from askput import ask

name = ask.string("Name", min_len=2)
age = ask.int("Age", min=18)
role = ask.choice("Role", ["Admin", "User", "Guest"], default="User")

if ask.confirm("Submit?", default=True):
    print(name, age, role)
```

```text
Name: Basil
Age: twelve
Error: enter a whole number
Age: 12
Error: value must be >= 18
Age: 21
Role:
  1. Admin
  2. User
  3. Guest
Select option [User]: admin
Submit? (Y/n):
Basil 21 Admin
```

## Prompts

| Method | Returns | Options |
| --- | --- | --- |
| `ask.int(prompt)` | `int` | `min`, `max` |
| `ask.float(prompt)` | `float` | `min`, `max` |
| `ask.string(prompt)` | `str` | `min_len`, `max_len` |
| `ask.email(prompt)` | `str` | |
| `ask.url(prompt)` | `str` | `schemes` |
| `ask.date(prompt)` | `datetime.date` | `fmt`, `min`, `max` |
| `ask.path(prompt)` | `pathlib.Path` | `must_exist`, `kind` (`"file"` or `"dir"`) |
| `ask.pattern(prompt, regex)` | `str` | `message` |
| `ask.multi(prompt)` | `list[str]` | `separator`, `min_items`, `max_items` |
| `ask.choice(prompt, choices)` | the chosen item | |
| `ask.multi_choice(prompt, choices)` | list of chosen items | `min_items`, `max_items` |
| `ask.confirm(prompt)` | `bool` | |
| `ask.confirm_phrase(prompt, phrase)` | `True` | |
| `ask.password(prompt)` | `str` | `confirm` |
| `ask.password_strong(prompt)` | `str` | `min_len`, `require_symbol`, `confirm` |
| `ask.timed(prompt)` | `str` | `timeout` |

## Shared options

### Defaults and optional answers

`default` is returned when the answer is blank. Use `None` to make a prompt optional. The password prompts and `confirm_phrase` don't take a default.

```python
port = ask.int("Port", min=1, max=65535, default=8080)  # Port [8080]:
website = ask.url("Website", default=None)              # Website (optional):
```

### Limited attempts

`attempts` works on every prompt except `timed`.

```python
from askput import TooManyAttemptsError, ask

try:
    ask.confirm_phrase("Delete everything?", "DELETE", attempts=3)
except TooManyAttemptsError:
    print("Cancelled")
```

### Your own checks

`validate` receives the converted value. Raise `ValueError` to show a message, or return `False` to reject the answer. It works on `int`, `float`, `string`, `email`, `url`, `date`, `path`, `pattern` and `multi`.

```python
def even(n):
    if n % 2:
        raise ValueError("enter an even number")

seats = ask.int("Seats", validate=even)
```

## More examples

```python
import datetime

from askput import ask

start = ask.date("Start date", min=datetime.date.today())
born = ask.date("Date of birth", fmt="%d/%m/%Y")
config = ask.path("Config file", must_exist=True, kind="file")
toppings = ask.multi_choice("Toppings", ["Cheese", "Olives", "Basil"], max_items=2)
code = ask.pattern("Code", r"^[A-Z]{3}\d{3}$", message="use a code like ABC123")
password = ask.password_strong("New password", confirm=True)
answer = ask.timed("Quick! 7 x 8?", timeout=5, default="no answer")
```

`timed` raises `TimeoutError` when time runs out, unless it has a default. It can only interrupt a real terminal. With piped input, IDLE or a notebook, the time is checked after the answer arrives.

## Development

```bash
pip install -e ".[dev]"
pytest
```

Changes are listed in the [changelog](https://github.com/1-basil/askput/blob/main/CHANGELOG.md).

## License

[MIT](https://github.com/1-basil/askput/blob/main/LICENSE)
