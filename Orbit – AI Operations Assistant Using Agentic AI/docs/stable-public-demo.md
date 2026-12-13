# Free stable ngrok evaluation address

**Live demo:** [IIT_Patna_Batch2_Orbit_KrishnaDatta_RadhaKrishna](https://growing-oil-cinch.ngrok-free.dev). Public access verified on 13 December 2026.

Orbit and Ollama run on the team's computer. A free ngrok account supplies an assigned development domain that stays the same across tunnel restarts. The computer, internet connection, Ollama and launcher must remain running for the demo to work. This is not an always-on cloud deployment.

## Configure once

Download the official ngrok agent from [ngrok](https://ngrok.com/download/windows), sign in to its dashboard and follow its local agent authentication instructions. Keep the authtoken private and outside the repository. For the prepared evaluation computer, `local-tools/ngrok/Connect_Orbit_Ngrok.ps1` outside the repository accepts the token through a masked prompt and creates a local `ngrok.yml`. A successful setup prints `Local ngrok configuration is ready`.

## Start from the Orbit project folder

Keep `qwen2.5:3b` installed in Ollama. Use the project virtual environment:

```powershell
$ngrokTool = Read-Host 'Full path to ngrok.exe'
$ngrokConfig = Read-Host 'Full path to your private ngrok.yml'
.\.venv\Scripts\python.exe scripts/public_demo.py --provider ngrok --ngrok $ngrokTool --ngrok-config $ngrokConfig
```

The launcher validates the configuration before starting the app, tests the three tools with real Ollama in a temporary database, preserves existing public demo tickets in `data/evaluation-public.db`, and starts Streamlit on localhost port 8507. It publishes only the app; the Ollama endpoint stays local. Request inspection and the Streamlit agent testing API are disabled. `--port 8508` selects another available local port.

Copy the printed `PUBLIC URL` only after checking it in a browser. The free account supplies its domain automatically; the evaluation label `IIT_Patna_Batch2_Orbit_KrishnaDatta_RadhaKrishna` does not rename that domain. Visitors may need to click ngrok's **Visit Site** notice. Account usage limits apply; review the [current free-plan limits](https://ngrok.com/docs/pricing-limits).

Logs and a session receipt are kept under ignored `.public-demo/`, or the directory selected by `--state-dir`. Do not publish credential files or raw agent logs. Ctrl+C stops the app and tunnel started by the launcher; an already-running Ollama service remains running. Reuse the same account to retain its assigned address on restart.

If setup reports a missing configuration file, rerun local authentication and check the exact path. A browser login alone does not authenticate the local ngrok executable. Do not replace submission links until a real public address has been verified.

The [Cloudflare temporary link](free-public-demo.md) remains an alternative. Paid Render deployment is not required for this route.

See ngrok's [agent quickstart](https://ngrok.com/docs/gateway/endpoints/agent-cli-quickstart) and [browser warning explanation](https://ngrok.com/docs/faq/browser-warning).
