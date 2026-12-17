"""Load and validate serial console definitions from TOML."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import tomllib


class ConfigurationError(ValueError):
    """Raised when the console configuration is invalid."""


@dataclass(frozen=True, slots=True)
class Console:
    name: str
    device: Path
    baudrate: int = 115200
    bytesize: int = 8
    parity: str = "N"
    stopbits: float = 1


_VALID_BYTESIZES = {5, 6, 7, 8}
_VALID_PARITIES = {"N", "E", "O", "M", "S"}
_VALID_STOPBITS = {1, 1.5, 2}


def load_consoles(path: str | Path) -> list[Console]:
    """Read console definitions from *path* and return them in file order."""
    config_path = Path(path)
    try:
        with config_path.open("rb") as stream:
            data = tomllib.load(stream)
    except OSError as exc:
        raise ConfigurationError(f"Cannot read configuration {config_path}: {exc}") from exc
    except tomllib.TOMLDecodeError as exc:
        raise ConfigurationError(f"Invalid TOML in {config_path}: {exc}") from exc

    entries = data.get("consoles")
    if not isinstance(entries, list) or not entries:
        raise ConfigurationError("Configuration must contain at least one [[consoles]] entry")

    consoles: list[Console] = []
    names: set[str] = set()
    for index, entry in enumerate(entries, start=1):
        if not isinstance(entry, dict):
            raise ConfigurationError(f"Console entry {index} must be a table")

        name = entry.get("name")
        device = entry.get("device")
        if not isinstance(name, str) or not name.strip():
            raise ConfigurationError(f"Console entry {index} must have a non-empty name")
        name = name.strip()
        if name in names:
            raise ConfigurationError(f"Duplicate console name: {name}")
        if not isinstance(device, str) or not device.strip():
            raise ConfigurationError(f"Console {name!r} must have a device path")
        device_path = Path(device)
        if not device_path.is_absolute():
            raise ConfigurationError(f"Device path for {name!r} must be absolute: {device}")

        baudrate = _integer(entry, "baudrate", 115200, name, minimum=1)
        bytesize = _integer(entry, "bytesize", 8, name, minimum=5)
        parity = entry.get("parity", "N")
        stopbits = entry.get("stopbits", 1)
        if bytesize not in _VALID_BYTESIZES:
            raise ConfigurationError(f"Unsupported bytesize for {name!r}: {bytesize}")
        if not isinstance(parity, str) or parity.upper() not in _VALID_PARITIES:
            raise ConfigurationError(f"Unsupported parity for {name!r}: {parity!r}")
        if (
            isinstance(stopbits, bool)
            or not isinstance(stopbits, (int, float))
            or stopbits not in _VALID_STOPBITS
        ):
            raise ConfigurationError(f"Unsupported stopbits for {name!r}: {stopbits!r}")

        consoles.append(Console(name, device_path, baudrate, bytesize, parity.upper(), stopbits))
        names.add(name)

    return consoles


def _integer(entry: dict, key: str, default: int, name: str, minimum: int) -> int:
    value = entry.get(key, default)
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ConfigurationError(f"Invalid {key} for {name!r}: {value!r}")
    return value
