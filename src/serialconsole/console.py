"""Interactive terminal bridge between the SSH client and a serial device."""

from __future__ import annotations

import os
import select
import stat
import sys
import termios
import tty

import serial

from .config import Console


class ConsoleError(RuntimeError):
    """Raised when a serial console cannot be opened or used."""


def run_console(console: Console) -> None:
    """Connect the current terminal to a serial port until Ctrl+] is pressed."""
    device = console.device
    try:
        device_mode = device.stat().st_mode
    except FileNotFoundError as exc:
        raise ConsoleError(f"Device is not present: {device}") from exc
    except OSError as exc:
        raise ConsoleError(f"Cannot inspect device {device}: {exc}") from exc
    if not stat.S_ISCHR(device_mode):
        raise ConsoleError(f"Device is not a character device: {device}")

    try:
        connection = serial.Serial(
            port=str(device),
            baudrate=console.baudrate,
            bytesize=console.bytesize,
            parity=console.parity,
            stopbits=console.stopbits,
            timeout=0,
            write_timeout=2,
            exclusive=True,
        )
    except (serial.SerialException, OSError, ValueError) as exc:
        if (
            isinstance(exc, serial.SerialException)
            and "could not exclusively lock port" in str(exc).casefold()
        ):
            raise ConsoleError(
                f"{console.name} is already in use. "
                "Is someone else connected to this port?"
            ) from exc
        raise ConsoleError(f"Cannot open {device}: {exc}") from exc

    stdin_fd = sys.stdin.fileno()
    try:
        original_terminal = termios.tcgetattr(stdin_fd)
    except (OSError, termios.error) as exc:
        connection.close()
        raise ConsoleError(f"Interactive terminal is unavailable: {exc}") from exc

    print(f"Connected to {console.name} ({device}) at {console.baudrate} baud.")
    print("Press Ctrl+] to disconnect.")
    try:
        tty.setraw(stdin_fd)
        while True:
            readable, _, _ = select.select([stdin_fd, connection.fileno()], [], [])
            if stdin_fd in readable:
                data = os.read(stdin_fd, 4096)
                if not data:
                    break
                if b"\x1d" in data:
                    prefix = data.split(b"\x1d", 1)[0]
                    if prefix:
                        connection.write(prefix)
                    break
                connection.write(data)
            if connection.fileno() in readable:
                data = connection.read(4096)
                if data:
                    os.write(sys.stdout.fileno(), data)
    except (OSError, serial.SerialException) as exc:
        raise ConsoleError(f"Serial session ended: {exc}") from exc
    finally:
        # Always release the serial device, even if restoring the local
        # terminal settings fails (for example, after an SSH disconnect).
        try:
            termios.tcsetattr(stdin_fd, termios.TCSADRAIN, original_terminal)
        finally:
            connection.close()
        print(f"\r\nDisconnected from {console.name}.")
