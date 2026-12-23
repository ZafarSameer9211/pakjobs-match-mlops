import pytest


@pytest.fixture(autouse=True)
def isolated_files(tmp_path, monkeypatch):
    """Tests never touch the real release state or logs."""
    monkeypatch.setenv("STATE_FILE", str(tmp_path / "state.json"))
    monkeypatch.setenv("LOG_FILE", str(tmp_path / "requests.jsonl"))
    monkeypatch.delenv("ENABLE_FAULT_INJECTION", raising=False)
    return tmp_path
