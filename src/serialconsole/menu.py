"""Text menu for selecting a configured serial console."""

from __future__ import annotations

from collections.abc import Callable, Sequence

from .config import Console
from .console import ConsoleError, run_console


def run_menu(
    consoles: Sequence[Console],
    *,
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], None] = print,
    session_fn: Callable[[Console], None] = run_console,
) -> None:
    """Display the menu and launch sessions until the user chooses to quit."""
    while True:
        output_fn("\nAvailable serial consoles:")
        for number, console in enumerate(consoles, start=1):
            output_fn(f"  {number:>2}. {console.name} ({console.device})")
        output_fn("   q. Quit")
        try:
            choice = input_fn("Select a console: ").strip()
        except EOFError:
            return

        if choice.lower() in {"q", "quit", "exit"}:
            return
        if not choice.isdecimal() or not 1 <= int(choice) <= len(consoles):
            output_fn("Invalid selection. Enter a listed number or 'q'.")
            continue

        console = consoles[int(choice) - 1]
        try:
            session_fn(console)
        except ConsoleError as exc:
            output_fn(f"Unable to connect to {console.name}: {exc}")
