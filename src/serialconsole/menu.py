"""Single-key menu for selecting a configured serial console."""

from __future__ import annotations

import os
import sys
import termios
import tty
from collections.abc import Callable, Sequence

from .config import Console
from .console import ConsoleError, run_console


SELECTION_KEYS = "123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def _read_key() -> str:
    """Read one key immediately, restoring the terminal before returning."""
    fd = sys.stdin.fileno()
    original_terminal = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd)
        key = os.read(fd, 1)
        return key.decode("ascii", errors="ignore") if key else ""
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, original_terminal)


def run_menu(
    consoles: Sequence[Console],
    *,
    output_fn: Callable[[str], None] = print,
    key_reader: Callable[[], str] = _read_key,
    session_fn: Callable[[Console], None] = run_console,
) -> None:
    """Display the menu and launch sessions until the user chooses to quit."""
    if len(consoles) > len(SELECTION_KEYS):
        raise ValueError(f"At most {len(SELECTION_KEYS)} consoles can be selected.")

    while True:
        output_fn("\nAvailable serial consoles:")
        for key, console in zip(SELECTION_KEYS, consoles):
            output_fn(f"  {key}. {console.name} ({console.device})")
        output_fn("  Q. Quit")
        output_fn("Select a console (press one key): ")

        try:
            choice = key_reader()
        except EOFError:
            return

        if not choice:
            return
        choice = choice.upper()
        if choice == "Q":
            return

        if len(choice) != 1 or choice not in SELECTION_KEYS[: len(consoles)]:
            output_fn("Invalid selection. Press a listed key or Q to quit.")
            continue

        console = consoles[SELECTION_KEYS.index(choice)]
        try:
            session_fn(console)
        except ConsoleError as exc:
            output_fn(f"Unable to connect to {console.name}: {exc}")
