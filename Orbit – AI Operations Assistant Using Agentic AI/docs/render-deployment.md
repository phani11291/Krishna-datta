# Render deployment preparation

Status: **prepared, not yet deployed or cloud-verified**. No public app URL exists yet.

Preparation checks passed: official Render Blueprint JSON-schema validation, startup-script compilation, isolated mocked
checks for fallback rejection and child-process cleanup, and the existing 55 application tests. Docker was unavailable
locally, so these checks do not establish that the image builds or runs successfully on Render.

The user selected Render with persistent ticket storage. `render.yaml` proposes one paid Docker web service in Singapore
with 2 CPU / 8 GB RAM and a 20 GB disk. This is a starting configuration for CPU inference, not a measured performance
guarantee. Review Render's actual current compute and disk price before authorizing resource creation.

## Deployment design

The Docker image combines Python 3.13, Streamlit and Ollama. `deploy/start_cloud.py` starts Ollama on container loopback,
ensures `qwen2.5:3b` exists, seeds only missing fictional records, checks real model inference, and then starts Streamlit on
Render's `PORT`. It monitors both services and stops children on shutdown. The public service exposes Streamlit only.
The local Streamlit agent test API is not enabled.

The disk at `/var/data/orbit` stores `tickets.db` and `models/`. Redeploying or restarting the same service should retain
that disk's contents. A deleted disk is not recoverable through this application. Keep one service instance for this SQLite
design. Conversation checkpoints remain in memory and reset on restart. The Docker build copies only application code,
the lock file, startup code and fictional JSON inputs, excluding the local environment and databases.

The Ollama image currently follows its official `latest` tag. Pin its tested digest after the first successful cloud build
to make the container inputs reproducible. Linux container dependency compatibility, model startup duration, mounted-disk
permissions and cloud resource usage still need a real build and runtime verification.

## Publication steps

1. Commit and push the reviewed deployment files to the linked GitHub repository.
2. Sign in to Render, connect GitHub if needed, and choose **New > Blueprint** for the repository.
   Set the Blueprint path to `Orbit – AI Operations Assistant Using Agentic AI/render.yaml`. Its service root directory is `Orbit – AI Operations Assistant Using Agentic AI`.
   This remains a paid option; the current evaluation uses the free temporary tunnel.
3. Review the proposed single web service, Singapore region, compute plan and disk. Confirm current pricing with the owner
   before creating paid resources. Automatic deploys are off in this configuration.
4. Start the approved deployment and inspect logs. The first model download may take several minutes. Startup deliberately
   fails if the real model is unavailable instead of presenting a fallback-only evaluation app as GenAI deployment success.
5. If startup exceeds the platform's limit, inspect the actual failure and move model provisioning into an appropriate
   staged deployment or separate private inference service. Do not silently switch to rules to declare success.
6. Wait for successful service deployment and a healthy `/_stcore/health`. Copy the actual assigned HTTPS URL.
7. Open the HTTPS app, submit a knowledge question and verify `LLM: ollama/qwen2.5:3b`. Then check all three tools,
   edit/review/confirm, duplicate blocking, unknown ticket and invalid employee.
8. Create one fictional test ticket, restart the service, and look it up again to verify mounted-disk persistence.
9. Add the verified URL and observed results to the README and submission form. Until then, keep deployment marked pending.

This remains a public evaluation demo using shared fictional records. It does not authenticate employees or isolate each
visitor's tickets. Use only fictional data. Production access control, backups and operational monitoring remain future work.

## Optional local container rehearsal

Requires a running Docker engine. This computer's Docker engine was unavailable during preparation, so no successful local
container build is claimed. Application regression tests and source validation are separate from cloud/container verification.

```powershell
docker build -t orbit-evaluation .
docker run --rm --name orbit-evaluation -p 8506:10000 -v orbit-evaluation-data:/var/data/orbit orbit-evaluation
```

Open `http://127.0.0.1:8506` after startup completes. Reuse the named volume to verify persistence across container restarts.

## Provider references

- [Render Docker services](https://render.com/docs/docker)
- [Render persistent disks](https://render.com/docs/disks)
- [Render Blueprint reference](https://render.com/docs/blueprint-spec)
- [Render current pricing](https://render.com/pricing)
- [Official Ollama image source](https://github.com/ollama/ollama/blob/main/Dockerfile)
