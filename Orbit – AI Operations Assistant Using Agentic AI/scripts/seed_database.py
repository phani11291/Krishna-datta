import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from src.config import Settings
from src.tools import Store

r = Store(Settings.from_env()).seed()
print(f"Seed complete. New employees: {r['employees']}, new tickets: {r['tickets']} (0 means already seeded).")
