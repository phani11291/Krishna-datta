"""Fail on a wrong route OR fallback; tests real model behavior, not just availability."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from src.config import Settings
from src.llm import LLMRouter

CASES = [
    ("How do I reset my VPN password?", "knowledge", None),
    ("What steps can I take to fix a slow laptop?", "knowledge", None),
    ("How can I reconnect to office Wi-Fi?", "knowledge", None),
    ("My VPN isn't working, please raise a ticket", "create", "Network"),
    ("I have a monitor issue, screen flickers", "create", "Hardware"),
    ("Please create a ticket for email not sending", "create", "Software"),
    ("What is the status of TCK-1002?", "lookup", None),
    ("Can you check the status of my laptop issue?", "lookup", None),
    ("hello", "clarify", None),
]


def evaluate(router, cases=CASES):
    failures = []
    for text, expected_intent, expected_category in cases:
        decision, source = router.classify(text)
        ok = (source.startswith("LLM:") and decision.intent == expected_intent
              and (expected_category is None or decision.category == expected_category))
        print(f"{'PASS' if ok else 'FAIL'} {text!r} -> {decision.intent}/{decision.category} via {source}", flush=True)
        if not ok:
            failures.append(text)
    print(f"\n{len(cases) - len(failures)}/{len(cases)} routes correct using a real model.")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(evaluate(LLMRouter(Settings.from_env())))
