import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from src.graph import Assistant

a, tid = Assistant(), Assistant.new_thread()
print("Orbit CLI. Type 'quit' to exit.")
while (t := input("you> ").strip()) not in {"quit", "exit"}:
    o = a.chat(tid, t)
    print(f"orbit> {o['response']}\n  [{o['intent_source']}]")
