import os
import pty
import termios
from pathlib import Path

import pytest

from serialconsole import console as console_module
from serialconsole.config import Console
from serialconsole.console import ConsoleError, run_console


def test_missing_device_reports_clear_error(tmp_path):
    device = tmp_path / "missing-serial-device"
    console = Console("Router", device)

    with pytest.raises(ConsoleError, match="Device is not present"):
        run_console(console)


def test_regular_file_is_rejected_as_device(tmp_path):
    device = tmp_path / "not-a-device"
    device.write_text("not a character device", encoding="utf-8")
    console = Console("Router", device)

    with pytest.raises(ConsoleError, match="not a character device"):
        run_console(console)


def test_exclusive_lock_conflict_has_plain_language_message(monkeypatch):
    master_fd, slave_fd = pty.openpty()
    try:
        device = Path(os.ttyname(slave_fd))
        console = Console("Test Router", device)

        def raise_lock_error(**_kwargs):
            raise console_module.serial.SerialException(
                f"Could not exclusively lock port {device}: "
                "[Errno 11] Resource temporarily unavailable"
            )

        monkeypatch.setattr(console_module.serial, "Serial", raise_lock_error)

        with pytest.raises(
            ConsoleError,
            match=r"Test Router is already in use\\. Is someone else connected to this port\\?",
        ):
            run_console(console)
    finally:
        os.close(master_fd)
        os.close(slave_fd)


def test_ctrl_right_bracket_returns_to_menu_and_closes_device(monkeypatch):
    master_fd, slave_fd = pty.openpty()
    stdin = os.fdopen(os.dup(slave_fd), "rb", buffering=0)
    monkeypatch.setattr(console_module.sys, "stdin", stdin)
    original_terminal = termios.tcgetattr(stdin.fileno())
    writes = []

    class FakeConnection:
        closed = False

        def fileno(self):
            return 123

        def write(self, data):
            writes.append(data)
            return len(data)

        def close(self):
            self.closed = True

    connection = FakeConnection()
    monkeypatch.setattr(
        console_module.serial, "Serial", lambda **_kwargs: connection
    )

    def select_with_escape(_readers, _writes, _errors):
        os.write(master_fd, b"payload\\x1d")
        return ([stdin.fileno()], [], [])

    monkeypatch.setattr(console_module.select, "select", select_with_escape)

    try:
        run_console(Console("Router", Path("/dev/null")))

        assert writes == [b"payload"]
        assert connection.closed
        assert termios.tcgetattr(stdin.fileno()) == original_terminal
    finally:
        stdin.close()
        os.close(master_fd)
        os.close(slave_fd)
