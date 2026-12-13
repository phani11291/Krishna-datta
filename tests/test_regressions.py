"""Behavioral regressions found during the project review."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import src.llm as llm
from src.config import Settings
from src.graph import Assistant
from src.models import CreateTicketRequest
from src.tools import Store
from scripts.smoke_test_llm import evaluate


def request(employee="EMP1024", summary="External monitor flickers", category="Hardware"):
    return CreateTicketRequest(employee_id=employee, summary=summary, category=category)


def test_ollama_uses_schema_and_demonstrations(monkeypatch):
    seen = {}
    def post(url, headers, payload, timeout):
        seen.update(payload)
        return {"message": {"content": '{"intent":"knowledge","category":null}'}}
    monkeypatch.setattr(llm, "_post", post)
    decision, source = llm.LLMRouter(Settings()).classify("How do I reset my VPN password?")
    assert decision.intent == "knowledge" and source.startswith("LLM: ollama/")
    assert seen["format"]["additionalProperties"] is False
    assert len(seen["messages"]) > 2


def test_unexpected_model_fields_are_rejected(monkeypatch):
    monkeypatch.setattr(llm, "_post", lambda *a: {"message": {"content": '{"intent":"create","approved":true}'}})
    decision, source = llm.LLMRouter(Settings()).classify("How do I reset my VPN password?")
    assert decision.intent == "knowledge" and source.startswith("RULES-FALLBACK")


@pytest.mark.parametrize("fallback", [False, True])
def test_live_smoke_rejects_wrong_route_or_fallback(fallback):
    class Router:
        def classify(self, text):
            return llm.IntentDecision(intent="create" if not fallback else "knowledge"), "RULES-FALLBACK: test" if fallback else "LLM: ollama/test"
    assert evaluate(Router(), [("How do I reset my VPN password?", "knowledge", None)]) == 1


def test_live_smoke_checks_every_case_not_only_last():
    class Router:
        def classify(self, text):
            return llm.IntentDecision(intent="clarify"), "LLM: ollama/test"
    assert evaluate(Router(), [("VPN how-to", "knowledge", None), ("hello", "clarify", None)]) == 1


def test_settings_load_local_provider_and_timeout(monkeypatch):
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    monkeypatch.setenv("LLM_TIMEOUT", "17")
    s = Settings.from_env()
    assert s.llm_provider == "ollama" and s.llm_timeout == 17


@pytest.mark.parametrize("summary", ["My laptop was stolen", "My laptop overheats every morning", "My laptop screen is cracked"])
def test_different_laptop_problems_are_not_slow_laptop_duplicates(store, summary):
    assert store.find_active_duplicate("EMP1024", summary)["status"] == "none"
    assert store.create_ticket(request(summary=summary))["status"] == "created"


def test_vpn_password_problem_is_not_connection_drop_duplicate(store):
    assert store.find_active_duplicate("EMP1024", "VPN password reset is failing")["status"] == "none"


def test_paraphrased_connection_drop_is_duplicate(store):
    r = store.find_active_duplicate("EMP1024", "VPN disconnects several times a day")
    assert r["status"] == "duplicate" and r["ticket"].ticket_id == "TCK-1002"


def test_distinct_explicit_assets_do_not_match(store):
    assert store.create_ticket(request(summary="Monitor asset MON100 flickers"))["status"] == "created"
    assert store.create_ticket(request(summary="Monitor asset MON200 flickers"))["status"] == "created"


def test_concurrent_duplicate_check_is_atomic(store):
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(store.create_ticket, [request(), request()]))
    assert sorted(r["status"] for r in results) == ["created", "duplicate"]
    assert store.count() == 5


def test_direct_tool_rejects_unknown_employee(store):
    assert store.create_ticket(request(employee="EMP9999"))["status"] == "invalid_employee"
    assert store.count() == 4


def test_connections_are_closed_without_garbage_collection(store):
    store.list_tickets()
    store.ticket_lookup("TCK-1002")
    store.find_active_duplicate("EMP1024", "VPN broken")
    # On Windows this fails if a sqlite handle remains open.
    Path(store.s.database_path).unlink()
    assert not Path(store.s.database_path).exists()


@pytest.mark.parametrize("content", ['[{}]', '{}', '[{"keywords":"vpn"}]', '{bad json'])
def test_malformed_kb_returns_tool_error(settings, tmp_path, content):
    bad = tmp_path / "bad.json"
    bad.write_text(content, encoding="utf-8")
    settings.knowledge_path = str(bad)
    bot = Assistant(settings)
    out = bot.chat("bad", "How do I reset my VPN password?")
    assert out["error"] and "couldn't read the knowledge base" in out["response"]


def test_ticket_listing_failure_is_not_empty_success(settings, tmp_path):
    settings.database_path = str(tmp_path / "missing" / "db.sqlite")
    assert Store(settings).list_tickets()["status"] == "tool_error"


def test_unexpected_tool_failure_does_not_crash_chat(bot, monkeypatch):
    def broken(*args):
        raise RuntimeError("test failure")
    monkeypatch.setattr(bot.store, "knowledge_search", broken)
    out = bot.chat("bad", "How do I reset my VPN password?")
    assert out["tool_result"]["status"] == "tool_error"
    assert "can't confirm" in out["response"]
    assert not out["awaiting_confirmation"]


def test_category_is_inferred_from_followup_issue(bot):
    bot.chat("edit", "Please raise a support ticket")
    bot.chat("edit", "My monitor flickers every minute")
    out = bot.chat("edit", "EMP1026")
    assert out["category"] == "Hardware" and out["awaiting_confirmation"]


def test_edit_requires_new_details_and_a_fresh_confirmation(bot):
    original = bot.chat("edit", "Please raise a ticket for my flickering monitor EMP1026")
    first_review = original["review_id"]
    out = bot.chat("edit", "edit")
    assert out["editing_ticket"] and not out["awaiting_confirmation"]
    assert not bot.chat("edit", "yes")["awaiting_confirmation"]
    assert bot.store.count() == 4
    revised = bot.chat("edit", "Change the issue to my keyboard disconnecting every minute")
    assert revised["awaiting_confirmation"] and revised["review_id"] != first_review
    assert "keyboard" in revised["issue_description"] and bot.store.count() == 4
    bot.chat("edit", "confirm")
    saved = bot.store.ticket_lookup("TCK-1005")["ticket"]
    assert "keyboard" in saved.summary and "monitor" not in saved.summary
    assert bot.store.count() == 5


def test_direct_correction_at_review_invalidates_prior_review(bot):
    old = bot.chat("edit", "Please raise a ticket for my monitor flickering EMP1026")
    new = bot.chat("edit", "Actually my keyboard disconnects")
    assert "keyboard" in new["issue_description"]
    assert new["review_id"] != old["review_id"] and bot.store.count() == 4
    bot.chat("edit", "no")
    assert bot.store.count() == 4


def test_employee_and_category_corrections_preserve_issue(bot):
    bot.chat("edit", "Please raise a ticket for my monitor flickering EMP1026")
    out = bot.chat("edit", "Employee: EMP1025")
    assert out["employee_id"] == "EMP1025" and "monitor" in out["issue_description"]
    out = bot.chat("edit", "Change category to Software")
    assert out["category"] == "Software" and "monitor" in out["issue_description"]
    bot.chat("edit", "no")
    assert bot.store.count() == 4


def app_test(tmp_path, monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "rules")
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "ui.db"))
    return AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=30).run()


def click(app, label):
    next(b for b in app.button if b.label == label).click().run()
    assert not app.exception


def test_ui_edit_form_reviews_before_creating(tmp_path, monkeypatch):
    app = app_test(tmp_path, monkeypatch)
    app.chat_input[0].set_value("Please raise a ticket for my monitor flickering EMP1026").run()
    assert not app.exception
    click(app, "Edit ticket")
    app.text_input(key="edit_employee").set_value("EMP1025")
    app.selectbox(key="edit_category").select("Hardware")
    app.text_area(key="edit_issue").set_value("My keyboard disconnects every minute")
    click(app, "Review changes")
    assert app.session_state.assistant.store.count() == 4
    click(app, "Confirm ticket")
    saved = app.session_state.assistant.store.ticket_lookup("TCK-1005")["ticket"]
    assert saved.employee_id == "EMP1025" and "keyboard" in saved.summary
    assert app.session_state.assistant.store.count() == 5


def test_ui_reports_database_listing_error(tmp_path, monkeypatch):
    monkeypatch.setattr(Store, "list_tickets", lambda self: {"status":"tool_error", "error":"test", "tickets":[]})
    app = app_test(tmp_path, monkeypatch)
    assert not app.exception and any("not an empty ticket list" in e.value for e in app.error)


def test_ui_catches_workflow_exception(tmp_path, monkeypatch):
    def broken(*args):
        raise RuntimeError("test failure")
    monkeypatch.setattr(Assistant, "chat", broken)
    app = app_test(tmp_path, monkeypatch)
    app.chat_input[0].set_value("How do I reset my VPN password?").run()
    assert not app.exception
    assert any("can't confirm the outcome" in m.value for m in app.markdown)
    assert app.error
