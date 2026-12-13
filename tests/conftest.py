import pytest
from src.config import Settings
from src.graph import Assistant
from src.tools import Store


@pytest.fixture
def settings(tmp_path):
    return Settings(llm_provider="rules", database_path=str(tmp_path / "t.db"))


@pytest.fixture
def store(settings):
    s = Store(settings); s.seed(); return s


@pytest.fixture
def bot(settings):
    return Assistant(settings)
