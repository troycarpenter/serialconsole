"""Command-line entry point."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import sys

from .config import ConfigurationError, load_consoles
from .menu import run_menu

DEFAULT_CONFIG = Path("/etc/serialconsole/consoles.toml")


def main() -> int:
    parser = argparse.ArgumentParser(description="Select and connect to a serial console")
    parser.add_argument(
        "-c", "--config",
        default=os.environ.get("SERIALCONSOLE_CONFIG", str(DEFAULT_CONFIG)),
        help="TOML configuration file (default: %(default)s)",
    )
    args = parser.parse_args()

    try:
        consoles = load_consoles(args.config)
    except ConfigurationError as exc:
        print(f"serialconsole: {exc}", file=sys.stderr)
        return 2

    run_menu(consoles)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
