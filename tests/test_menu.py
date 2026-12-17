from pathlib import Path

from serialconsole.config import Console
from serialconsole.menu import run_menu


def test_invalid_single_key_does_not_launch_session():
    console = Console("Router", Path("/dev/ttyUSB0"))
    keys = iter(["0", "Z", "q"])
    launched = []
    output = []

    run_menu(
        [console],
        key_reader=lambda: next(keys),
        output_fn=output.append,
        session_fn=launched.append,
    )

    assert launched == []
    assert sum("Invalid selection" in line for line in output) == 2


def test_numeric_key_launches_expected_console():
    first = Console("Router", Path("/dev/ttyUSB0"))
    second = Console("Switch", Path("/dev/ttyUSB1"))
    keys = iter(["2", "q"])
    launched = []

    run_menu(
        [first, second],
        key_reader=lambda: next(keys),
        output_fn=lambda _line: None,
        session_fn=launched.append,
    )

    assert launched == [second]


def test_alphabetic_keys_select_consoles_after_nine():
    consoles = [
        Console(f"Console {number}", Path(f"/dev/ttyUSB{number}"))
        for number in range(11)
    ]
    keys = iter(["A", "b", "q"])
    launched = []

    run_menu(
        consoles,
        key_reader=lambda: next(keys),
        output_fn=lambda _line: None,
        session_fn=launched.append,
    )

    assert launched == [consoles[9], consoles[10]]


def test_end_of_input_exits_menu():
    console = Console("Router", Path("/dev/ttyUSB0"))

    run_menu(
        [console],
        key_reader=lambda: "",
        output_fn=lambda _line: None,
        session_fn=lambda _console: None,
    )
