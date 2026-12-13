import ssl

import pytest
from PyQt5.QtCore import QSettings

from tdmgr.mqtt import MqttClient, expand_fulltopic
from tdmgr.run import _migrate_legacy_tls_version


@pytest.mark.parametrize(
    "fulltopic, expected",
    [
        ("%prefix%/%topic%/", ['tele/#', 'stat/#']),
        ("%prefix%/%topic%", ['tele/#', 'stat/#']),
        ("+/%prefix%/%topic%/", ['+/tele/#', '+/stat/#']),
        ("+/%prefix%/%topic%", ['+/tele/#', '+/stat/#']),
    ],
)
def test_expand_fulltopic(fulltopic, expected):
    result = expand_fulltopic(fulltopic)

    assert result == expected


@pytest.mark.parametrize(
    "legacy_byte, expected",
    [
        (r"\x5", "TLSv1.2"),
        (r"\x4", "TLSv1.1"),
        (r"\x3", "TLSv1"),
        (r"\x99", "TLSv1.2"),
    ],
)
def test_migrate_legacy_tls_version(tmp_path, legacy_byte, expected):
    ini_file = tmp_path / "tdm.ini"
    ini_file.write_text(
        "[General]\n"
        "devices_short_version=true\n"
        f"tls_version=@Variant(\\0\\0\\0\\x7f\\0\\0\\0\\xePyQt_PyObject\\0\\0\\0\\0'\\x80\\x5"
        f"\\x95\\x1c\\0\\0\\0\\0\\0\\0\\0\\x8c\\x3ssl\\x94\\x8c\\n_SSLMethod\\x94\\x93\\x94"
        f"K{legacy_byte}\\x85\\x94R\\x94.)\n",
        encoding="utf-8",
    )

    assert _migrate_legacy_tls_version(str(ini_file)) is True
    assert _migrate_legacy_tls_version(str(ini_file)) is False

    settings = QSettings(str(ini_file), QSettings.IniFormat)
    assert settings.value("devices_short_version", False, bool) is True
    assert settings.value("tls_version", "", str) == expected


def test_mqtt_client_tls_context_uses_tls_version(monkeypatch):
    client = MqttClient()
    client.hostname = "127.0.0.1"
    client.setSSL("/unused/ca.crt", True, "TLSv1.2")

    monkeypatch.setattr(client.m_client, "connect", lambda *a, **kw: None)
    monkeypatch.setattr(client.m_client, "loop_start", lambda: None)

    client.connectToHost()

    assert client.m_tls_is_set is True
    assert client.m_client._ssl_context.minimum_version == ssl.TLSVersion.TLSv1_2
    assert client.m_client._ssl_context.check_hostname is False
