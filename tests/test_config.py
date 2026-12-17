from pathlib import Path

import pytest

from serialconsole.config import ConfigurationError, load_consoles


def write_config(tmp_path: Path, content: str) -> Path:
    path = tmp_path / "consoles.toml"
    path.write_text(content, encoding="utf-8")
    return path


def test_loads_console_defaults_and_custom_settings(tmp_path):
    path = write_config(tmp_path, '''
[[consoles]]
name = "Router"
device = "/dev/serial/by-id/usb-router"

[[consoles]]
name = "Switch"
device = "/dev/COM02"
baudrate = 9600
bytesize = 7
parity = "E"
stopbits = 2
''')

    consoles = load_consoles(path)

    assert consoles[0].name == "Router"
    assert consoles[0].baudrate == 115200
    assert consoles[0].bytesize == 8
    assert consoles[0].parity == "N"
    assert consoles[1].baudrate == 9600
    assert consoles[1].bytesize == 7
    assert consoles[1].parity == "E"
    assert consoles[1].stopbits == 2


@pytest.mark.parametrize("entry", [
    'name = "Router"',
    'name = "Router"\ndevice = "relative/device"',
    'name = "Router"\ndevice = "/dev/ttyUSB0"\nbaudrate = 0',
    'name = "Router"\ndevice = "/dev/ttyUSB0"\nbytesize = 9',
    'name = "Router"\ndevice = "/dev/ttyUSB0"\nstopbits = [1, 2]',
])
def test_rejects_invalid_entries(tmp_path, entry):
    path = write_config(tmp_path, f"[[consoles]]\n{entry}\n")
    with pytest.raises(ConfigurationError):
        load_consoles(path)


def test_rejects_duplicate_names(tmp_path):
    path = write_config(tmp_path, '''
[[consoles]]
name = "Router"
device = "/dev/ttyUSB0"
[[consoles]]
name = "Router"
device = "/dev/ttyUSB1"
''')
    with pytest.raises(ConfigurationError, match="Duplicate"):
        load_consoles(path)


def test_rejects_empty_configuration(tmp_path):
    path = write_config(tmp_path, 'title = "empty"\n')
    with pytest.raises(ConfigurationError, match="at least one"):
        load_consoles(path)
