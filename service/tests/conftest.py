import pytest


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    """Every test gets its own empty database file. No test ever touches service/data/."""
    path = tmp_path / "db" / "handshake.sqlite3"
    monkeypatch.setenv("HANDSHAKE_DB_PATH", str(path))
    return path
