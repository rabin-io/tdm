# Tasmota Device Manager (TDM) - Agent Guide

## Project Overview

TDM is a PyQt5 desktop GUI for discovering, monitoring, and managing IoT devices running [Tasmota](https://tasmota.github.io/docs/) firmware. It communicates with devices over MQTT and provides device configuration, telemetry monitoring, rules editing, relay/shutter control, and GPIO management.

- **Package name:** `tdmgr` (PyPI)
- **Entry point:** `tdmgr/run.py:start()` → CLI command `tdmgr`
- **License:** GPLv3
- **Minimum Tasmota firmware:** 6.6.0.17

## Tech Stack

| Component | Version | Purpose |
|-----------|---------|---------|
| Python | >=3.8 | Runtime |
| PyQt5 | >=5.14.2, <6 | GUI framework, signals/slots, QSettings, model-view |
| paho-mqtt | >=1.4, <2 | MQTT communication with Tasmota devices |
| pydantic | ==2.5.2 | Data validation for Tasmota status/telemetry schemas |
| setuptools-scm | >=8 | Version from git tags (calendar versioning: YYYY.M.patch) |
| PyInstaller | >=4 | Standalone binary builds |
| pytest | ==7.4.3 | Testing |

## Architecture

```
run.py (entry point, QApplication setup)
  └── MainWindow (GUI/dialogs/main.py)
        ├── MqttClient (mqtt.py) ← paho-mqtt + Qt signals
        │     └── Message (mqtt.py) ← topic parsing, payload decoding
        ├── TasmotaEnvironment (tasmota/environment.py)
        │     └── TasmotaDevice[] (tasmota/device.py)
        │           └── Pydantic schemas (schemas/status.py)
        ├── TasmotaDevicesModel (models/devices.py) ← QAbstractTableModel
        └── Dock widgets: DevicesListWidget, ConsoleWidget, RulesWidget, TelemetryWidget
```

**Message flow:** MQTT broker → `MqttClient.on_message()` → `messageSignal` → `MainWindow` → `TasmotaDevice.process_message()` → Pydantic schema parsing → Qt model/UI updates.

**Configuration:** QSettings INI files (`tdm.cfg` for app, `devices.cfg` for device list). Location determined by CLI args (`--local`, `--config-location`) or OS default.

## Project Structure

```
tdmgr/
├── run.py                  # Entry point, CLI args, logging, QApplication
├── mqtt.py                 # MqttClient (QObject), Message class, topic expansion
├── tasmota/
│   ├── device.py           # TasmotaDevice - device state, message processing
│   ├── environment.py      # TasmotaEnvironment - device collection
│   ├── discovery.py        # Device discovery logic (LWT-based)
│   └── commands.py         # Tasmota command definitions
├── schemas/
│   ├── status.py           # Pydantic models for STATUS0-12, STATE, rules, etc.
│   ├── discovery.py        # Discovery response schema
│   └── result.py           # Command result schemas
├── models/
│   ├── devices.py          # QAbstractTableModel for device list
│   └── roles.py            # Qt custom data roles (DeviceRoles enum)
├── GUI/
│   ├── dialogs/
│   │   ├── main.py         # MainWindow - central orchestrator
│   │   ├── broker.py       # MQTT broker connection dialog
│   │   ├── timers.py       # Timer configuration
│   │   └── ...             # Other dialogs (gpio, modules, templates, etc.)
│   ├── devices.py          # DevicesListWidget with context menus, custom delegates
│   ├── console.py          # MQTT console widget
│   ├── rules.py            # Rules editor widget
│   ├── telemetry.py        # Telemetry display widget
│   ├── widgets.py          # Reusable UI components (GroupBoxV/H, etc.)
│   └── icons.py            # Embedded SVG icon data (~2300 lines, do not edit manually)
tests/
├── conftest.py             # Fixtures: device, state_message, get_payload()
├── test_device.py          # Device message matching, template, IP
├── test_mqtt.py            # MQTT topic expansion
├── test_message.py         # Message parsing
├── test_environment.py     # Environment tests
└── status_parsing/
    ├── test_status_schemas.py  # Schema validation against real firmware JSON
    └── jsonfiles/              # Test data from Tasmota 8.5.1, 14.2.0.4
```

## Development Setup

```bash
python3 -m venv .venv
.venv/bin/pip install --upgrade pip wheel setuptools
.venv/bin/pip install -r requirements_dev.txt
# or: make dev-setup
```

## Code Style

- **Formatter:** black with single quotes (`-S`), line length 100
- **Import sorting:** isort with black profile, line length 100
- **Linter:** flake8, ignores E203/E402/W503, max line length 100
- **Indent:** 4 spaces, LF line endings, UTF-8
- **Naming:** PascalCase classes, snake_case functions/vars, UPPER_SNAKE constants, camelCase for Qt signals
- **Config:** `tox.ini` (flake8, isort), `.editorconfig`

Run all checks:
```bash
make check-and-fix   # isort + black + flake8
```

## Running Tests

```bash
pytest
pytest -v
pytest tests/status_parsing/  # schema parsing tests only
```

## Building

**PyPI wheel:**
```bash
pip install build
python -m build
```

**Standalone binary (PyInstaller):**
```bash
pip install -r requirements_build.txt
pyinstaller tdmgr.spec
```

## CI/CD (GitHub Actions)

| Workflow | Trigger | What it does |
|----------|---------|-------------|
| `format.yml` | PR, manual | Checks isort, black, flake8 |
| `pytest.yml` | PR, manual | Runs pytest on Python 3.8 |
| `release.yml` | push to master/develop | Builds Windows/macOS binaries via PyInstaller |
| `release_pypi.yml` | push to master | Builds and uploads wheel to PyPI |

## Key Conventions for Agents

1. **Do not edit `GUI/icons.py`** — it contains embedded SVG data and is not hand-edited.
2. **Pydantic schemas** in `schemas/status.py` use `StatusBaseModel` which allows extra fields and logs warnings. New Tasmota status fields should be added to the appropriate schema class.
3. **MQTT topics** follow Tasmota's FullTopic pattern: `%prefix%/%topic%/` by default. Topic matching uses regex in `Message.match_fulltopic()`.
4. **Qt Model-View pattern** — device data flows through `TasmotaDevicesModel`. Don't bypass the model to update the UI directly.
5. **Version** is derived from git tags via setuptools-scm. Don't hardcode versions; `tdmgr/_version.py` is auto-generated.
6. **paho-mqtt <2 and PyQt5 <6** — these upper bounds are intentional. Don't upgrade without testing migration paths.
7. When adding new Tasmota commands or status fields, add corresponding test data in `tests/status_parsing/jsonfiles/`.
