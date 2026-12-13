import src.llm as llm
from src.config import Settings
from src.llm import LLMRouter, parse_decision


def test_parse_json_with_noise():
    d = parse_decision('Sure! {"intent": "Create", "category": "network"}')
    assert d.intent == "create" and d.category == "Network"


def test_parse_null_category():
    assert parse_decision('{"intent":"knowledge","category":"null"}').category is None


def test_fallback_is_visible_when_ollama_down():
    r = LLMRouter(Settings(llm_provider="ollama", ollama_base_url="http://127.0.0.1:9", llm_timeout=1))
    d, src = r.classify("How do I reset my VPN password?")
    assert d.intent == "knowledge" and src.startswith("RULES-FALLBACK") and "ollama" in src


def test_llm_path_used_when_provider_answers(monkeypatch):
    monkeypatch.setattr(llm, "_post", lambda *a, **k: {"content": [{"text": '{"intent":"lookup","category":null}'}]})
    r = LLMRouter(Settings(llm_provider="anthropic", anthropic_api_key="x"))
    d, src = r.classify("anything")
    assert d.intent == "lookup" and src.startswith("LLM: anthropic")


def test_garbage_model_output_is_not_trusted(monkeypatch):
    monkeypatch.setattr(llm, "_post", lambda *a, **k: {"content": [{"text": '{"intent":"delete_all_tickets"}'}]})
    r = LLMRouter(Settings(llm_provider="anthropic", anthropic_api_key="x"))
    d, src = r.classify("How do I reset my VPN password?")
    assert d.intent == "knowledge" and "unusable" in src


def test_auto_without_keys_goes_ollama_then_rules():
    assert LLMRouter(Settings(llm_provider="auto")).chain() == ["ollama"]
