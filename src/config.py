"""Application settings read from environment variables / .env."""
import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
try:  # optional dependency
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:
    pass


def _path(value: str) -> str:
    p = Path(value)
    return str(p if p.is_absolute() else (ROOT / p).resolve())


@dataclass
class Settings:
    llm_provider: str = "ollama"        # auto | anthropic | openai | ollama | rules
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:3b"
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-haiku-5-5"
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o-mini"
    llm_timeout: float = 60.0
    database_path: str = str(ROOT / "data" / "it_support.db")
    knowledge_path: str = str(ROOT / "data" / "knowledge_base.json")
    employees_path: str = str(ROOT / "data" / "employees.json")
    tickets_path: str = str(ROOT / "data" / "sample_tickets.json")

    @classmethod
    def from_env(cls) -> "Settings":
        g = os.getenv
        d = cls()
        return cls(
            llm_provider=g("LLM_PROVIDER", d.llm_provider).lower(),
            ollama_base_url=g("OLLAMA_BASE_URL", d.ollama_base_url),
            ollama_model=g("OLLAMA_MODEL", d.ollama_model),
            anthropic_api_key=g("ANTHROPIC_API_KEY", ""),
            anthropic_model=g("ANTHROPIC_MODEL", d.anthropic_model),
            openai_api_key=g("OPENAI_API_KEY", ""),
            openai_base_url=g("OPENAI_BASE_URL", d.openai_base_url),
            openai_model=g("OPENAI_MODEL", d.openai_model),
            llm_timeout=float(g("LLM_TIMEOUT", str(d.llm_timeout))),
            database_path=_path(g("DATABASE_PATH", d.database_path)),
            knowledge_path=_path(g("KNOWLEDGE_PATH", d.knowledge_path)),
        )
