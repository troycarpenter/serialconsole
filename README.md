# serialconsole

Expose configured serial ports through SSH using a simple interactive menu. Users connect with their normal SSH client, choose a console, and work with its serial terminal. No Telnet listener or additional network service is required.

## Features

- Configuration-driven menu using TOML.
- Single-key console selection: **1**–**9**, then **A**–**Z; no Enter required.
- Arbitrary absolute device paths, including `/dev/COMxx`, `/dev/serial/by-id/...`, and `/dev/serial/by-path/...`.
- Per-console baud rate, data bits, parity, and stop bits.
- Device presence and character-device checks before opening a port.
- Exclusive serial-port access where supported by the operating system.
- Ctrl+] disconnects from the current console and returns to the menu.

## Requirements

- Linux with Python 3.11 or newer.
- Access to the configured serial devices.
- A terminal-based SSH client.
- The account running serialconsole must have read/write permission on the serial devices.

On Debian, install the runtime prerequisites:

```sh
sudo apt install python3 python3-venv
```

## Install

From a checkout of this repository:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
```

The `serialconsole` command is then available in that virtual environment.

## Configuration

Copy the example file and edit it for your hardware:

```sh
sudo install -d -m 0755 /etc/serialconsole
sudo install -m 0644 config/consoles.example.toml /etc/serialconsole/consoles.toml
```

Each console is a separate `[[consoles]]` table:

```toml
[[consoles]]
name = "Router"
device = "/dev/serial/by-id/usb-Example_Adapter-if00-port0"
baudrate = 115200
bytesize = 8
parity = "N"
stopbits = 1
```

Only `name` and `device` are required. Defaults are 115200 baud, 8 data bits, no parity, and 1 stop bit. Device paths must be absolute.

### Choosing a device path

Use whichever stable naming method suits the hardware:

- **`/dev/serial/by-id/`**: usually the best choice when the USB serial adapter exposes a unique serial number. The path follows the adapter if it is moved to another USB port.
- **`/dev/serial/by-path/`**: identifies the physical USB connection. Useful for adapters without unique serial numbers, but changes if the adapter is moved to another port or hub.
- **Custom udev symlinks** such as **`/dev/COM01`**: useful when you want short, human-assigned names or need to identify multi-port adapters by hub/interface position. These require local udev rules.

The application does not create or manage these names. It accepts any absolute device path that resolves to a character device.

The example configuration preserves the 11 console labels and `/dev/COM01` through `/dev/COM11` paths from the original installation. Replace those paths with your own device names as needed.

## Run

Run with the default configuration path:

```sh
serialconsole
```

Or specify a different configuration file:

```sh
serialconsole --config ./config/consoles.example.toml
```

The configuration path can also be set with `SERIALCONSOLE_CONFIG`.

Press the displayed single-character key (**1**–**9**, then **A**–**Z**) to connect immediately; Enter is not required. Press **Ctrl+]** to close the serial session and return to the menu, or **Q** to exit.

## SSH deployment

A common deployment is a dedicated, unprivileged Unix account whose SSH sessions start serialconsole automatically. Grant that account access to the serial devices (on Debian, this commonly means membership in the `dialout` group).

After installing the application and configuration for that account, add an OpenSSH `Match User` block either directly to `/etc/ssh/sshd_config` or in a drop-in file under `/etc/ssh/sshd_config.d/` (for example, `/etc/ssh/sshd_config.d/serialconsole.conf`). Debian's default OpenSSH configuration includes this drop-in directory; if using another distribution, confirm that `sshd_config` has an appropriate `Include` directive.

```text
Match User serial
    ForceCommand /path/to/serialconsole-venv/bin/serialconsole
    DisableForwarding yes
    PermitTTY yes
```

Replace the account name and executable path to match the installation. Put the block in only one location. Validate the SSH configuration with `sudo sshd -t` before reloading or restarting sshd. Keep an administrative SSH path available while testing. Do not grant the dedicated account sudo access.

The forced-command setup is an example deployment pattern, not an installer. Review the account's authorized keys and SSH policy for your environment.

## Updating an installed checkout

When the repository is updated, pull the changes into the source checkout and reinstall the package into the virtual environment used by the SSH `ForceCommand`. For the example deployment path used on `telos`:

```sh
cd /opt/serialconsole-src && sudo git pull --ff-only && sudo /opt/serialconsole-venv/bin/pip install --upgrade /opt/serialconsole-src
```

The source checkout update alone does not update the package installed in the virtual environment; the `pip install --upgrade` step is required. New SSH connections will use the updated application. No sshd reload or service restart is needed. An already-open SSH/serial session continues running the version it started with.

If the checkout or virtual environment is installed somewhere else, substitute those paths.

## Development and tests

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
pytest
```

## Limitations

- This initial version targets Linux terminals and serial devices.
- Serial settings are configured per console; interactive runtime changes are not provided.
- The application does not configure udev, user/group permissions, SSH accounts, or sshd.
- The serial session uses the connected terminal's dimensions and does not currently send terminal-resize notifications to the remote device.
