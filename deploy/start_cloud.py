"""Run Ollama and Streamlit together, keeping database and models on one disk.

Fail startup if the model cannot be pulled or produce a validated decision.
Supervise both children and release them when Render sends SIGTERM.
"""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]


def main():
    children = []

    def stop(signum, frame):
        raise SystemExit(0)

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    os.chdir(ROOT)
    os.environ.update(LLM_PROVIDER="ollama", OLLAMA_HOST="127.0.0.1:11434",
                      OLLAMA_BASE_URL="http://127.0.0.1:11434")
    os.environ.setdefault("OLLAMA_MODEL", "qwen2.5:3b")
    os.environ.setdefault("OLLAMA_MODELS", "/var/data/orbit/models")
    os.environ.setdefault("DATABASE_PATH", "/var/data/orbit/tickets.db")
    os.environ.setdefault("LLM_TIMEOUT", "120")
    Path(os.environ["OLLAMA_MODELS"]).mkdir(parents=True, exist_ok=True)
    Path(os.environ["DATABASE_PATH"]).parent.mkdir(parents=True, exist_ok=True)
    port = int(os.environ.get("PORT", "10000"))
    if not 1 <= port <= 65535:
        raise ValueError("PORT must be between 1 and 65535")
    try:
        print("Starting private loopback Ollama service", flush=True)
        model_server = subprocess.Popen(["ollama", "serve"])
        children.append(model_server)
        deadline = time.monotonic() + 120
        while time.monotonic() < deadline:
            if model_server.poll() is not None:
                raise RuntimeError("Ollama exited during startup")
            try:
                with urlopen("http://127.0.0.1:11434/api/tags", timeout=2) as response:
                    json.load(response)
                break
            except (URLError, TimeoutError, ValueError):
                time.sleep(0.5)
        else:
            raise RuntimeError("Ollama was not ready within 120 seconds")

        print("Ensuring configured model is available on the persistent disk", flush=True)
        pull = subprocess.Popen(["ollama", "pull", os.environ["OLLAMA_MODEL"]])
        children.append(pull)
        if pull.wait(timeout=1200) != 0:
            raise RuntimeError("Model download failed")
        subprocess.run([sys.executable, "scripts/seed_database.py"], check=True, timeout=60)

        # The model's first inference can take longer on a cold CPU host.
        sys.path.insert(0, str(ROOT))
        from src.config import Settings
        from src.llm import LLMRouter
        decision, engine = LLMRouter(Settings.from_env()).classify("How do I reset my VPN password?")
        if not engine.startswith("LLM: ollama/") or decision.intent != "knowledge":
            raise RuntimeError("Real Ollama readiness check failed; refusing fallback-only startup")
        print(f"Model ready: {engine}", flush=True)
        app = subprocess.Popen([
            sys.executable, "-m", "streamlit", "run", "app.py",
            "--server.address=0.0.0.0", f"--server.port={port}",
            "--server.headless=true", "--browser.gatherUsageStats=false",
        ])
        children.append(app)
        while True:
            if model_server.poll() is not None or app.poll() is not None:
                raise RuntimeError("A required service exited")
            time.sleep(1)
    finally:
        for child in reversed(children):
            if child.poll() is None:
                child.terminate()
        for child in reversed(children):
            try:
                child.wait(timeout=15)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=5)


if __name__ == "__main__":
    main()
