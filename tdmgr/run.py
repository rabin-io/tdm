#!/usr/bin/env python
import argparse
import logging
import os
import pathlib
import re
import sys
from logging.handlers import TimedRotatingFileHandler

from PyQt5.QtCore import QDir, QSettings
from PyQt5.QtWidgets import QApplication

from tdmgr.GUI import icons  # noqa: F401
from tdmgr.GUI.dialogs.main import MainWindow

try:
    from tdmgr._version import version
except ImportError:
    version = ""


def configure_logging(args) -> None:
    log_path = os.path.join(QDir.tempPath(), "tdm.log")

    if args.local:
        log_path = "tdm.log"
    elif args.log_location:
        log_path = os.path.join(args.log_location, "tdm.log")

    logging.basicConfig(
        level="DEBUG" if args.debug else "INFO",
        datefmt="%Y-%m-%d %H:%M:%S",
        format="%(asctime)s [%(levelname)s] [%(filename)s] %(message)s",
    )

    logging.getLogger().addHandler(
        TimedRotatingFileHandler(filename=log_path, when="d", interval=1)
    )


LEGACY_SSL_METHOD_MAP = {"3": "TLSv1", "4": "TLSv1.1", "5": "TLSv1.2"}
LEGACY_TLS_VARIANT_RE = re.compile(r"^tls_version=@Variant\([^\r\n]*\)", re.MULTILINE)


def _migrate_legacy_tls_version(path: str) -> bool:
    """Replace pickled ssl._SSLMethod QVariant entries that crash QSettings on Python 3.15+."""
    if not os.path.isfile(path):
        return False
    with open(path, "r", encoding="utf-8", errors="surrogateescape") as f:
        content = f.read()

    def replace(match: re.Match) -> str:
        method = re.search(r"K\\x0?([345])", match.group(0))
        version = LEGACY_SSL_METHOD_MAP.get(method.group(1), "TLSv1.2") if method else "TLSv1.2"
        return f"tls_version={version}"

    updated, count = LEGACY_TLS_VARIANT_RE.subn(replace, content)
    if not count:
        return False
    with open(path, "w", encoding="utf-8", errors="surrogateescape") as f:
        f.write(updated)
    return True


def get_settings(args: argparse.Namespace, filename: str) -> QSettings:
    def open_settings() -> QSettings:
        if args.local:
            return QSettings(filename, QSettings.IniFormat)
        if args.config_location:
            return QSettings(os.path.join(args.config_location, filename), QSettings.IniFormat)
        return QSettings(QSettings.IniFormat, QSettings.UserScope, "tdm", filename)

    settings = open_settings()
    path = settings.fileName()
    if os.path.isfile(path):
        del settings
        _migrate_legacy_tls_version(path)
        return open_settings()
    return settings


def setup_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog='Tasmota Device Manager')
    parser.add_argument('--debug', action='store_true', help='Enable debugging')
    parser.add_argument(
        '--local',
        action='store_true',
        help='Store configuration and logs in the directory where TDM was started',
    )
    parser.add_argument('--config-location', type=pathlib.Path)
    parser.add_argument('--log-location', type=pathlib.Path)
    return parser


def start() -> None:
    parser = setup_parser()
    args = parser.parse_args()
    configure_logging(args)

    try:
        app = QApplication(sys.argv)
        app.lastWindowClosed.connect(app.quit)
        app.setStyle("Fusion")

        settings, devices = get_settings(args, "tdm"), get_settings(args, "devices")
        MW = MainWindow(version, settings, devices, args.debug)
        MW.show()
        sys.exit(app.exec_())

    except Exception as e:  # noqa: 722
        logging.exception("EXCEPTION: %s", e)
        print(
            f"TDM has crashed. Sorry for that. Check {os.path.join(QDir.tempPath(), 'tdm.log')} "
            f"for more information."
        )


if __name__ == "__main__":
    start()
