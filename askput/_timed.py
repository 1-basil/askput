"""Read one line from the terminal, giving up after a timeout."""

from __future__ import annotations

import sys
import time


def read_line(prompt: str, timeout: float) -> str:
    """Return the typed line, or raise ``TimeoutError``.

    A real terminal is interrupted when time runs out. Anything else (pipes,
    IDLE, notebooks) cannot be interrupted portably, so there the time is only
    checked once the line arrives.
    """
    # IDLE and notebooks replace sys.stdin; the console APIs can't see their input.
    stdin = sys.stdin
    if stdin is sys.__stdin__ and stdin is not None and stdin.isatty():
        print(prompt, end="", flush=True)
        if sys.platform == "win32":
            return _read_windows(timeout)
        else:
            return _read_posix(timeout)

    start = time.monotonic()
    value = input(prompt)
    if time.monotonic() - start > timeout:
        raise TimeoutError("input timed out")
    return value


if sys.platform == "win32":
    import msvcrt

    def _read_windows(timeout: float) -> str:
        deadline = time.monotonic() + timeout
        chars: list[str] = []
        while True:
            while msvcrt.kbhit():
                ch = msvcrt.getwch()
                if ch in "\r\n":
                    print()
                    # Characters outside the BMP arrive as two surrogates.
                    raw = "".join(chars).encode("utf-16-le", "surrogatepass")
                    return raw.decode("utf-16-le", "replace")
                if ch == "\x03":
                    raise KeyboardInterrupt
                if ch == "\x1a":
                    raise EOFError
                if ch == "\b":
                    if chars:
                        chars.pop()
                        print("\b \b", end="", flush=True)
                elif ch in "\x00\xe0" and msvcrt.kbhit():
                    msvcrt.getwch()  # second half of an arrow or function key
                elif ch >= " ":
                    chars.append(ch)
                    msvcrt.putwch(ch)
            if time.monotonic() >= deadline:
                print()
                raise TimeoutError("input timed out")
            time.sleep(0.02)

else:
    import select
    import termios

    def _read_posix(timeout: float) -> str:
        ready, _, _ = select.select([sys.stdin], [], [], timeout)
        if not ready:
            # Drop a half-typed answer so it doesn't leak into the next prompt.
            termios.tcflush(sys.stdin, termios.TCIFLUSH)
            print()
            raise TimeoutError("input timed out")
        line = sys.stdin.readline()
        if not line:
            raise EOFError
        return line.rstrip("\n")
