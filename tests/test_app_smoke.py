from pathlib import Path
from streamlit.testing.v1 import AppTest


def test_app_runs_and_answers(tmp_path, monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "rules")
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "ui.db"))
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=30).run()
    assert not at.exception
    at.chat_input[0].set_value("What is the status of TCK-1002?").run()
    assert not at.exception
    assert any("IN PROGRESS" in m.value for m in at.markdown)
