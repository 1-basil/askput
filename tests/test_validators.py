import datetime
from pathlib import Path

import pytest
from askput.validators import (
    validate_int,
    validate_float,
    validate_str,
    validate_email,
    validate_confirm,
    validate_choice,
    validate_pattern,
    validate_password_strength,
    validate_date,
    validate_option,
    validate_path,
    validate_url,
)


def test_validate_int():
    assert validate_int("5", min_value=1, max_value=10) == 5
    with pytest.raises(ValueError):
        validate_int("0", min_value=1)


def test_validate_float():
    assert validate_float("3.5", min_value=1) == 3.5
    with pytest.raises(ValueError):
        validate_float("abc")


def test_validate_str():
    assert validate_str("hello", min_len=2) == "hello"
    with pytest.raises(ValueError):
        validate_str("", min_len=1)


def test_validate_email():
    assert validate_email("a@b.com") == "a@b.com"
    with pytest.raises(ValueError):
        validate_email("invalid")


def test_validate_confirm():
    assert validate_confirm("y") is True
    assert validate_confirm("no") is False
    with pytest.raises(ValueError):
        validate_confirm("maybe")


def test_validate_choice():
    assert validate_choice("a", ["a", "b"]) == "a"
    with pytest.raises(ValueError):
        validate_choice("c", ["a", "b"])


def test_validate_pattern():
    assert validate_pattern("ABC123", r"^[A-Z]+\d+$") == "ABC123"
    with pytest.raises(ValueError):
        validate_pattern("abc", r"^[A-Z]+$")


def test_validate_password_strength():
    assert validate_password_strength("Strong123") == "Strong123"
    with pytest.raises(ValueError):
        validate_password_strength("weak")


@pytest.mark.parametrize("value", ["nan", "inf", "-inf"])
def test_validate_float_rejects_non_finite(value):
    with pytest.raises(ValueError):
        validate_float(value, min_value=0, max_value=10)


def test_number_errors_are_readable():
    with pytest.raises(ValueError, match="enter a whole number"):
        validate_int("abc")
    with pytest.raises(ValueError, match="enter a number"):
        validate_float("abc")


@pytest.mark.parametrize(
    "value",
    ["user+tag@gmail.com", "first.last@sub.example.co.uk", "  a@b.com  ", "o'x@a-b.io"],
)
def test_validate_email_accepts(value):
    assert validate_email(value) == value.strip()


@pytest.mark.parametrize(
    "value",
    [
        "",
        "..@..com",
        "a..b@c.com",
        ".a@c.com",
        "a@-c.com",
        "a@c",
        "a b@c.com",
        "a@@c.com",
    ],
)
def test_validate_email_rejects(value):
    with pytest.raises(ValueError):
        validate_email(value)


@pytest.mark.parametrize(
    "value", ["https://example.com", "http://localhost:8000/a?b=c", "http://[::1]/"]
)
def test_validate_url_accepts(value):
    assert validate_url(value) == value


@pytest.mark.parametrize(
    "value",
    ["", "example.com", "ftp://a.com", "https://", "http://a.com:x", "http://a b.com"],
)
def test_validate_url_rejects(value):
    with pytest.raises(ValueError):
        validate_url(value)


def test_validate_url_schemes():
    assert validate_url("ftp://a.com", schemes=["ftp"]) == "ftp://a.com"


def test_validate_date():
    low, high = datetime.date(2025, 1, 1), datetime.date(2025, 12, 31)
    assert validate_date("2025-01-01", min_value=low) == low
    assert validate_date("31/12/2025", fmt="%d/%m/%Y", max_value=high) == high
    with pytest.raises(ValueError, match="like 2025-12-31"):
        validate_date("2025-02-30")
    with pytest.raises(ValueError, match="on or after"):
        validate_date("2024-12-31", min_value=low)
    with pytest.raises(ValueError, match="on or before"):
        validate_date("2026-01-01", max_value=high)


def test_validate_path(tmp_path):
    file = tmp_path / "a file.txt"
    file.write_text("x")
    assert validate_path(str(file), must_exist=True, kind="file") == file
    assert validate_path(f'"{file}"') == file
    assert validate_path("~") == Path.home()
    assert validate_path(str(tmp_path / "new"), kind="file") == tmp_path / "new"
    with pytest.raises(ValueError, match="does not exist"):
        validate_path(str(tmp_path / "new"), must_exist=True)
    with pytest.raises(ValueError, match="not a file"):
        validate_path(str(tmp_path), kind="file")
    with pytest.raises(ValueError, match="not a directory"):
        validate_path(str(file), kind="dir")
    with pytest.raises(ValueError, match="enter a path"):
        validate_path("  ")


def test_validate_option():
    assert validate_option("2", ["a", "b"]) == "b"
    assert validate_option("B", ["a", "b"]) == "b"
    assert validate_option("a", ["A", "a"]) == "a"
    assert validate_option("20", [10, 20]) == 20
    for bad in ["0", "3", "-1", "", "c"]:
        with pytest.raises(ValueError):
            validate_option(bad, ["a", "b"])


def test_validate_password_symbol():
    assert validate_password_strength("Strong_123", require_symbol=True)
    with pytest.raises(ValueError, match="symbol"):
        validate_password_strength("Strong123", require_symbol=True)
