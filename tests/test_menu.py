from pathlib import Path

from serialconsole.config import Console
from serialconsole.menu import run_menu


def test_invalid_selection_does_not_launch_session():
    console = Console("Router", Path("/dev/ttyUSB0"))
    choices = iter(["0", "abc", "2", "q"])
    launched = []
    output = []

    run_menu(
        [console],
        input_fn=lambda _prompt: next(choices),
        output_fn=output.append,
        session_fn=launched.append,
    )

    assert launched == []
    assert sum("Invalid selection" in line for line in output) == 3


def test_valid_selection_launches_expected_console():
    first = Console("Router", Path("/dev/ttyUSB0"))
    second = Console("Switch", Path("/dev/ttyUSB1"))
    choices = iter(["2", "q"])
    launched = []

    run_menu(
        [first, second],
        input_fn=lambda _prompt: next(choices),
        output_fn=lambda _line: None,
        session_fn=launched.append,
    )

    assert launched == [second]


def test_end_of_input_exits_menu():
    console = Console("Router", Path("/dev/ttyUSB0"))

    def end_input(_prompt):
        raise EOFError

    run_menu(
        [console],
        input_fn=end_input,
        output_fn=lambda _line: None,
        session_fn=lambda _console: None,
    )
