from pathlib import Path

import pytest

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
