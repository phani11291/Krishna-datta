"""Real model + LangGraph + all three tools; only a temporary database is written."""
from dataclasses import replace
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.config import Settings
from src.graph import Assistant


def main():
    with TemporaryDirectory(prefix="orbit-live-") as folder:
        settings = replace(Settings.from_env(), database_path=str(Path(folder) / "tickets.db"))
        bot = Assistant(settings)
        thread = bot.new_thread()
        before = bot.store.count()

        def say(text):
            result = bot.chat(thread, text)
            print(f"USER: {text}\nORBIT: {result['response']}\nENGINE: {result['intent_source']}\n", flush=True)
            assert not result.get("error"), result
            return result

        result = say("How do I reset my VPN password?")
        assert result["intent_source"].startswith("LLM:"), "A real model is required; fallback does not pass."
        assert "KB-001" in result["sources"]
        assert "IN PROGRESS" in say("What is the status of TCK-1002?")["response"]
        result = say("I have a monitor issue, screen flickers")
        assert result["intent_source"].startswith("LLM:") and result["pending_action"] == "create"
        assert "employee ID" in result["response"]
        result = say("EMP1026")
        assert result["awaiting_confirmation"] and bot.store.count() == before
        old_review = result["review_id"]
        assert say("edit")["editing_ticket"]
        assert not say("yes")["awaiting_confirmation"] and bot.store.count() == before
        result = say("Issue: My keyboard disconnects during calls")
        assert result["awaiting_confirmation"] and result["review_id"] != old_review
        assert bot.store.count() == before
        result = say("confirm")
        assert result["tool_result"]["status"] == "created" and bot.store.count() == before + 1
        ticket_id = result["last_ticket_id"]
        saved = bot.store.ticket_lookup(ticket_id)["ticket"]
        assert saved.summary == "My keyboard disconnects during calls" and saved.status == "OPEN"
        assert ticket_id in say(f"Status of {ticket_id}")["response"]
        result = say("Please raise a ticket for my keyboard disconnecting during calls")
        assert "duplicate" in result["response"] and bot.store.count() == before + 1
        print("PASS: real-model KB, exact lookup, multi-turn editing, confirmation, persistence and duplicate protection.")


if __name__ == "__main__":
    main()
