# Free temporary public evaluation demo

Orbit and Ollama run on your computer. Cloudflare Quick Tunnel supplies a temporary HTTPS URL. This avoids a paid cloud
compute service and keeps the current local model. It does not create an always-on cloud deployment.

## Start

Install the official Windows cloudflared executable from
[Cloudflare's downloads page](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/downloads/).
Keep `qwen2.5:3b` installed in Ollama. From the Orbit project directory, run:

```powershell
# Set this to the actual location where you saved the official executable.
$tunnelTool = Read-Host 'Full path to cloudflared.exe'
.\.venv\Scripts\python.exe scripts/public_demo.py --cloudflared $tunnelTool
```

The launcher checks the real Ollama agent and all three tools in a temporary database, seeds the separate
`data/evaluation-public.db` only when records are missing, and starts a localhost-only Streamlit server on port 8507.
It then prints the generated `https://...trycloudflare.com` URL. Public requests reach this app, not the Ollama endpoint.
The Streamlit agent testing API is explicitly disabled.

The launcher retains logs and a session receipt under ignored `.public-demo/`. An explicit `--state-dir` can place these
outside the repository. `--port` selects another available local port. The normal `data/it_support.db` is unchanged.
Repeated starts preserve the public demo's existing tickets. The smoke check does not write into that public database.

## During the evaluation

- Keep the computer awake, connected to the internet, with the launcher and Ollama running.
- Anyone with the generated URL can use the fictional demo, including creating tickets. Share only fictional information.
- Tickets remain on this computer across restarts. The public URL changes when a new Quick Tunnel starts.
- Press Ctrl+C in the launcher terminal to stop the tunnel and its app. An Ollama service that was already running remains
  running. Closing the browser alone does not stop public sharing.
- These temporary tunnels have no uptime guarantee. Keep the captioned video available as evaluation evidence.

Cloudflare's [Quick Tunnel documentation](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/) describes the
temporary hostname, testing scope and limits. No Cloudflare account or domain is required for this route.

The separate Render Blueprint remains a paid deployment option. Do not apply it when using this free temporary route.
