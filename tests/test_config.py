from autocharging.config import Config


def test_logical_device_is_normalized(monkeypatch, tmp_path):
    monkeypatch.setenv("PLUG_BACKEND", "tuya")
    monkeypatch.setenv("DEVICE_ID", "test-device")
    monkeypatch.setenv("DEVICE_IP_ADDRESS", "127.0.0.1")
    monkeypatch.setenv("LOCAL_KEY", "test-key")
    monkeypatch.setenv("LOGICAL_DEVICE", "  DR_CHARGER  ")

    cfg = Config.from_env(tmp_path / "nonexistent.env")

    assert cfg.logical_device == "dr_charger"


def test_logical_device_defaults_to_empty(monkeypatch, tmp_path):
    monkeypatch.setenv("PLUG_BACKEND", "tuya")
    monkeypatch.setenv("DEVICE_ID", "test-device")
    monkeypatch.setenv("DEVICE_IP_ADDRESS", "127.0.0.1")
    monkeypatch.setenv("LOCAL_KEY", "test-key")
    monkeypatch.delenv("LOGICAL_DEVICE", raising=False)

    cfg = Config.from_env(tmp_path / "nonexistent.env")

    assert cfg.logical_device == ""
