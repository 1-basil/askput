import builtins
import datetime
import os
import subprocess
import sys

import pytest
from askput.core import TooManyAttemptsError, ask


def test_ask_int(monkeypatch):
    monkeypatch.setattr(builtins, "input", lambda _: "10")
    assert ask.int("Age", min=1, max=20) == 10


def test_ask_float(monkeypatch):
    monkeypatch.setattr(builtins, "input", lambda _: "2.5")
    assert ask.float("Price", min=1) == 2.5


def test_ask_string(monkeypatch):
    monkeypatch.setattr(builtins, "input", lambda _: "hello")
    assert ask.string("Name", min_len=2) == "hello"


def test_ask_email(monkeypatch):
    monkeypatch.setattr(builtins, "input", lambda _: "a@b.com")
    assert ask.email("Email") == "a@b.com"


def test_ask_confirm_yes(monkeypatch):
    monkeypatch.setattr(builtins, "input", lambda _: "y")
    assert ask.confirm("Continue") is True


def test_ask_confirm_no(monkeypatch):
    monkeypatch.setattr(builtins, "input", lambda _: "n")
    assert ask.confirm("Continue") is False


def test_ask_choice(monkeypatch):
    monkeypatch.setattr(builtins, "input", lambda _: "2")
    result = ask.choice("Select role", ["Admin", "User", "Guest"])
    assert result == "User"


def test_ask_multi(monkeypatch):
    monkeypatch.setattr(builtins, "input", lambda _: "a, b, c")
    assert ask.multi("Tags") == ["a", "b", "c"]


def test_ask_pattern(monkeypatch):
    monkeypatch.setattr(builtins, "input", lambda _: "ABC123")
    assert ask.pattern("Code", r"^[A-Z]+\d+$") == "ABC123"


def test_confirm_phrase(monkeypatch):
    monkeypatch.setattr(builtins, "input", lambda _: "DELETE")
    assert ask.confirm_phrase("Confirm", "DELETE") is True


def test_password_strong(monkeypatch):
    monkeypatch.setattr("getpass.getpass", lambda _: "Strong123")
    assert ask.password_strong("Password") == "Strong123"


@pytest.fixture
def answers(monkeypatch):
    """Feed answers to the prompts in order, and record the prompts shown."""

    def setup(*values):
        queue, prompts = list(values), []

        def reply(prompt=""):
            prompts.append(prompt)
            return queue.pop(0)

        monkeypatch.setattr(builtins, "input", reply)
        monkeypatch.setattr("getpass.getpass", reply)
        return prompts

    return setup


def test_repeats_until_valid(answers, capsys):
    prompts = answers("abc", "0", "5")
    assert ask.int("Age", min=1) == 5
    assert len(prompts) == 3
    out = capsys.readouterr().out
    assert "enter a whole number" in out
    assert "value must be >= 1" in out


def test_default(answers):
    prompts = answers("", "  ", "", "7")
    assert ask.int("Port", default=8080) == 8080
    assert ask.string("Name", default=None) is None
    assert ask.date("Day", "%d/%m/%Y", default=datetime.date(2025, 1, 2)).year == 2025
    assert ask.int("Port", default=8080) == 7
    assert prompts[:3] == ["Port [8080]: ", "Name (optional): ", "Day [02/01/2025]: "]


def test_blank_string_without_default(answers):
    answers("")
    assert ask.string("Name") == ""


def test_attempts(answers):
    prompts = answers("x", "y", "3")
    with pytest.raises(TooManyAttemptsError):
        ask.int("Age", attempts=2)
    assert len(prompts) == 2
    with pytest.raises(ValueError):
        ask.int("Age", attempts=0)


def test_validate_hook(answers, capsys):
    def even(n):
        if n % 2:
            raise ValueError("enter an even number")

    answers("3", "4", "5", "6")
    assert ask.int("Seats", validate=even) == 4
    assert "enter an even number" in capsys.readouterr().out
    assert ask.int("Seats", validate=lambda n: n > 5) == 6


@pytest.mark.parametrize(
    "call",
    [
        lambda: ask.int("x", min=5, max=1),
        lambda: ask.string("x", min_len=5, max_len=1),
        lambda: ask.choice("x", []),
        lambda: ask.choice("x", ["a"], default="b"),
        lambda: ask.multi_choice("x", ["a"], min_items=2),
        lambda: ask.multi("x", min_items=2, max_items=1),
    ],
)
def test_impossible_prompts_raise(answers, call):
    answers()
    with pytest.raises(ValueError):
        call()


def test_confirm_default(answers):
    prompts = answers("", "", "n")
    assert ask.confirm("Go?", default=True) is True
    assert ask.confirm("Go?", default=False) is False
    assert ask.confirm("Go?", default=True) is False
    assert prompts[:2] == ["Go? (Y/n): ", "Go? (y/N): "]


def test_choice_by_text_and_default(answers):
    answers("admin", "")
    assert ask.choice("Role", ["Admin", "User"]) == "Admin"
    assert ask.choice("Role", ["Admin", "User"], default="User") == "User"


def test_multi_choice(answers):
    answers("3, a, 3", "1,2,3", "1", "1,9", "2")
    options = ["a", "b", "c"]
    assert ask.multi_choice("Pick", options) == ["c", "a"]
    assert ask.multi_choice("Pick", options, max_items=2) == ["a"]
    assert ask.multi_choice("Pick", options) == ["b"]


def test_multi_limits(answers):
    answers("a", "a;b")
    assert ask.multi("Tags", separator=";", min_items=2) == ["a", "b"]


def test_url_and_path(answers, tmp_path):
    answers("nope", "https://a.com", str(tmp_path))
    assert ask.url("Site") == "https://a.com"
    assert ask.path("Folder", must_exist=True, kind="dir") == tmp_path


def test_password_confirm(answers, capsys):
    answers("one", "two", "one", "one")
    assert ask.password("Password", confirm=True) == "one"
    assert "do not match" in capsys.readouterr().out


def test_confirm_phrase_attempts(answers):
    answers("delete")
    with pytest.raises(TooManyAttemptsError):
        ask.confirm_phrase("Sure?", "DELETE", attempts=1)


def test_timed(answers, monkeypatch):
    answers("56", "")
    assert ask.timed("7 x 8?") == "56"
    assert ask.timed("7 x 8?", default="none") == "none"

    def late(prompt, timeout):
        raise TimeoutError("input timed out")

    monkeypatch.setattr("askput.core.read_line", late)
    assert ask.timed("7 x 8?", default="none") == "none"
    with pytest.raises(TimeoutError):
        ask.timed("7 x 8?")


@pytest.mark.skipif(sys.platform == "win32", reason="needs a pseudo-terminal")
def test_timed_interrupts_a_terminal():
    import pty

    code = (
        "import time; from askput import ask; s = time.monotonic()\n"
        "print('got', ask.timed('q', 1, default='late'), time.monotonic() - s < 3)\n"
        "print('next', input('n: '))\n"
    )
    master, slave = pty.openpty()
    proc = subprocess.Popen(
        [sys.executable, "-c", code], stdin=slave, stdout=subprocess.PIPE, text=True
    )
    os.write(master, b"half")  # never followed by Enter, so the prompt times out
    out = ""
    while "n: " not in out:
        out += proc.stdout.read(1)
    os.write(master, b"done\n")
    out += proc.communicate(timeout=10)[0]
    os.close(slave)
    os.close(master)
    assert "got late True" in out
    assert "next done" in out


@pytest.mark.skipif(sys.platform != "win32", reason="Windows console only")
def test_timed_windows_reader(monkeypatch):
    from askput import _timed

    keys = list("ab\bc\xe0H\r")
    monkeypatch.setattr(_timed.msvcrt, "kbhit", lambda: bool(keys))
    monkeypatch.setattr(_timed.msvcrt, "getwch", lambda: keys.pop(0))
    monkeypatch.setattr(_timed.msvcrt, "putwch", lambda ch: None)
    assert _timed._read_windows(1) == "ac"
    with pytest.raises(TimeoutError):
        _timed._read_windows(0.05)
