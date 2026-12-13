# Orbit - AI Operations Assistant

**IIT Patna / USDC GenAI final evaluation - Project 3: AI Operations Assistant Using Agentic AI.**

**Team Members**

- Nori Venkata Phani Krishna Datta
- Renduchintala Venkata Radha Krishna

**GitHub repository:** [phani11291/Krishna-datta](https://github.com/phani11291/Krishna-datta).

**Submission links:** [IIT_Patna_Batch2_Orbit_KrishnaDatta_RadhaKrishna](docs/evaluation/IIT_Patna_Batch2_Orbit_KrishnaDatta_RadhaKrishna_Submission_Links.md).

**Evaluation materials:** [PowerPoint, silent captioned demo video and transcript](docs/evaluation/README.md).
**Live demo:** [IIT_Patna_Batch2_Orbit_KrishnaDatta_RadhaKrishna](https://growing-oil-cinch.ngrok-free.dev) — verified ngrok address; keep the evaluation computer, Ollama and launcher running. Click **Visit Site** if ngrok displays its free-plan notice.
**Start or restart the demo:** [ngrok instructions](docs/stable-public-demo.md).
**Alternative temporary link:** [Cloudflare Quick Tunnel instructions](docs/free-public-demo.md).
**Optional paid cloud deployment:** [Render configuration and publication steps](docs/render-deployment.md), prepared and awaiting cloud verification.

Orbit is a local conversational IT-support assistant for a fictional organisation. It searches documented IT guidance,
looks up support tickets, and creates reviewed support requests through a controlled Python workflow.

## Problem statement

Employees often need to search help articles, locate a ticket number, or repeat issue details to obtain IT support.
A conversational assistant should identify the right operation, retain details across messages, and return evidence from
local records. It must handle missing information and failures honestly, and avoid unnecessary duplicate tickets or
unconfirmed writes. Orbit demonstrates this workflow using fictional data on a local machine.

## Solution and architecture

Streamlit sends each message to a LangGraph workflow. Local Ollama proposes a validated `{intent, category}` decision
when interpretation is needed. Python handles IDs, required fields, duplicate checks, review/edit/confirmation, tool
execution, and response formatting. Explicit IDs and confirmation replies take deterministic routes.

![Orbit architecture: Streamlit, LangGraph, local Ollama, three tools, memory, local data, and the ticket review loop](docs/architecture.svg)

[PNG diagram](docs/architecture.png) · [Architecture details and exact graph](docs/architecture.md) · [Mermaid source](docs/architecture.mmd)

| Tool | Data and behaviour | Evidence returned |
| --- | --- | --- |
| `knowledge_search` | Weighted keyword search over local JSON articles | Article IDs and stored instructions, or explicit no-result/error |
| `ticket_lookup` | Parameterized SQLite lookup by ticket ID | Exact stored status and fields, or not-found/error |
| `ticket_creation` | Validate employee/issue/category, check duplicates, review, obtain confirmation, save transactionally | Generated ID and stored `OPEN` status, or existing duplicate/error |

The model does not execute SQL or approve writes. Final factual answers are formatted from tool results. This version
uses model-selected routing to Python functions; it does not use Ollama's native `tool_calls` protocol or an unrestricted planning loop.

## Technology stack

| Component | Technology | Purpose |
| --- | --- | --- |
| Application | Python 3.13.15 in the verified Windows environment | Local modular application |
| Interface | Streamlit 1.68.0 | Chat, history, review/edit controls, source/trace visibility |
| Orchestration | LangGraph `StateGraph` and `MemorySaver` | Nodes, conditional edges, per-thread checkpoints |
| Model | Ollama with `qwen2.5:3b` | Local structured intent/category classification |
| Validation | Pydantic 2 | Model-output, ticket-input, knowledge-record contracts |
| Storage | SQLite and JSON | Durable tickets, employee seeds, knowledge articles |
| Testing/configuration | pytest, Streamlit AppTest, python-dotenv | Regression checks and local configuration |

`requirements.txt` lists minimum dependencies; `requirements-lock.txt` records the tested Windows/Python 3.13 versions.
Other operating systems and Python versions require their own verification. No API key or paid service is needed for the local path.

## Project structure

```text
Orbit – AI Operations Assistant Using Agentic AI/
├── app.py                         # Streamlit entry point
├── run_agent.ps1                   # Windows launcher using the project .venv
├── src/
│   ├── __init__.py
│   ├── config.py                  # Environment settings and project-relative paths
│   ├── models.py                  # Validated contracts and graph state
│   ├── llm.py                     # Provider adapters and visible rule fallback
│   ├── graph.py                   # Nodes, routing, memory, editing, confirmation
│   └── tools.py                   # JSON search and SQLite operations
├── data/
│   ├── employees.json             # Three fictional employees
│   ├── knowledge_base.json        # Eight fictional IT articles
│   └── sample_tickets.json        # Four stable seed tickets
├── scripts/
│   ├── seed_database.py           # Idempotent database initialization
│   ├── chat_cli.py                # Terminal alternative to Streamlit
│   ├── smoke_test_llm.py          # Real-model intent/category checks
│   └── smoke_test_agent.py        # Real-model end-to-end temporary-DB check
├── tests/                         # Tools, workflows, routing and UI regressions
├── docs/
│   ├── architecture.md            # Boundaries, graph, state and data flow
│   ├── architecture.mmd           # Exact executable graph as Mermaid
│   ├── architecture.svg           # Portable architecture image
│   ├── architecture.png           # Raster export for presentations
│   └── validation.md              # Recorded implementation and live-test evidence
├── requirements.txt
├── requirements-lock.txt
├── pytest.ini
├── .env.example
└── .gitignore
```

The generated `data/it_support.db`, `.env`, virtual environments, and caches are not submission source files.

## Fresh setup: Windows PowerShell

Prerequisites: Windows, Python 3.13, and Ollama installed. Package installation requires access to the Python package
registry; the model must be downloaded once. Git is needed to clone the repository. Orbit is inside its named project folder:

```powershell
git clone https://github.com/phani11291/Krishna-datta.git
cd Krishna-datta
Set-Location -LiteralPath "Orbit – AI Operations Assistant Using Agentic AI"
```

Alternatively, extract the repository's source archive and open PowerShell in the directory containing this README.

Run these commands in order. They do not require virtual-environment activation or a PowerShell execution-policy change:

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
Copy-Item .env.example .env
ollama list
```

If `qwen2.5:3b` is absent, download it:

```powershell
ollama pull qwen2.5:3b
```

Ensure the Ollama desktop application/service is running. If it is stopped, run `ollama serve` in a separate terminal.
Do not start a second server when one is already listening. Then continue in the project terminal:

```powershell
.\.venv\Scripts\python.exe scripts/seed_database.py
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe scripts/smoke_test_llm.py
.\.venv\Scripts\python.exe scripts/smoke_test_agent.py
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8502 --server.headless true --browser.gatherUsageStats false
```

Open **http://127.0.0.1:8502**. Keep the terminal running; stop Streamlit with **Ctrl+C**.
For later launches, use the last command or `./run_agent.ps1` if your normal PowerShell policy permits local scripts.
`./run_agent.ps1 -Port 8503` selects another port. An environment created on another machine should be recreated, not copied.

The seed command creates three employees and four tickets on an empty database. Running it again should report zero
new records; it does not erase or reset existing tickets. Do not overwrite an existing `.env` when merely restarting the app.

## Configuration

The `.env.example` defaults to local Ollama with blank hosted-provider keys. Copy it to `.env` and change only the settings needed.

| Variable | Default | Purpose |
| --- | --- | --- |
| `LLM_PROVIDER` | `ollama` | `ollama`, `rules`, `anthropic`, `openai`, or explicit `auto` |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Local model-service endpoint |
| `OLLAMA_MODEL` | `qwen2.5:3b` | Installed local model identifier |
| `LLM_TIMEOUT` | `60` | Model request timeout in seconds |
| `DATABASE_PATH` | `./data/it_support.db` | SQLite path, relative to the project or absolute |
| `KNOWLEDGE_PATH` | `data/knowledge_base.json` | Optional override for local knowledge data |
| `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL` | Blank key; model setting in example | Optional hosted Anthropic adapter; not required/tested live for this submission path |
| `OPENAI_API_KEY`, `OPENAI_BASE_URL`, `OPENAI_MODEL` | Blank key; endpoint/model in example | Optional OpenAI-compatible adapter; compatibility is provider-dependent |

`auto` tries configured Anthropic, then OpenAI-compatible credentials, then Ollama. It may send prompts to a hosted service;
use `ollama` for the local-only route. Hosted adapters need separate credentials/model validation if you choose to use them.
`LOG_LEVEL` in the example is informational; the current application does not read it to configure logging.

When a model call fails or produces unusable output, the interface reports **RULES-FALLBACK** and uses deterministic rules.
`LLM_PROVIDER=rules` explicitly selects offline routing. Offline mode is useful for diagnostics and automated tests;
**demonstrate real Ollama inference for the GenAI evaluation**. The smoke scripts fail if fallback substitutes for a real model.

## Sample inputs and outputs

These are representative outputs. For the multi-turn creation example, use a freshly seeded database and a new conversation.
Generated IDs depend on existing records; `TCK-1005` is expected only after the four original seeds.

### 1. Knowledge search

```text
You: How do I reset my VPN password?
Orbit: Reset your VPN password
       1. Open the Acme employee portal and choose Account settings.
       2. Select Reset VPN password and complete the verification prompt.
       3. Reconnect to the VPN using your new password.
       Source: KB-001 (KB-007 may also appear as related guidance).
```

The intent-engine label should show `LLM: ollama/qwen2.5:3b`. Article text is fictional and is not guidance for a real employer's systems.

### 2. Exact ticket lookup

```text
You: What is the status of TCK-1002?
Orbit: TCK-1002 — status IN PROGRESS
       VPN connection drops intermittently
       Category: Network · Employee: EMP1024
       Source: ticket store
```

The stored value is `IN_PROGRESS`; display formatting replaces the underscore with a space. Explicit ticket IDs are routed by Python.

### 3. Multi-turn creation and editing

```text
You: I have a monitor issue, screen flickers
Orbit: To raise a ticket I still need your employee ID (e.g. EMP1024).
You: EMP1026
Orbit: Ready to create this ticket? [issue, employee and Hardware category]
       Nothing is saved until you confirm.
You: edit
Orbit: Tell me the corrected issue, employee ID, or category, or use the edit form.
You: Issue: My keyboard disconnects during calls
Orbit: Ready to create this ticket? [revised keyboard issue]
You: confirm
Orbit: Done — your ticket TCK-1005 has been created with status OPEN.
```

The UI also has **Confirm ticket**, **Edit ticket**, and **Cancel ticket** controls. Edit opens a form; **Review changes**
validates all revised fields and creates a fresh review. Opening edit invalidates the old approval. Changing an issue
recomputes its category; changing only the employee preserves its description. A standalone yes during editing does not save anything.

### 4. Negative cases

| Input/action | Expected result |
| --- | --- |
| `My VPN isn't working; please raise a ticket.` then `EMP1024` in a new conversation | Existing active TCK-1002; no duplicate |
| `Please raise a ticket for my laptop being stolen EMP1024` | Review a separate issue; slowness is not theft. Cancel to avoid a write. |
| `What is the status of TCK-9999?` | Explicit not-found response, no invented status |
| Create a request with `EMP9999` | Reject employee and retain issue details |
| `no` or Cancel ticket during creation | Cancel with no insert |
| New conversation | Clear chat/checkpoint state; stored tickets remain |
| Unavailable database or malformed knowledge file | Explicit error, not a fabricated result or an empty successful list |

Demo employees are EMP1024 (Alex Sharma), EMP1025 (Sam Rao), and EMP1026 (Priya Nair). These are fictional identifiers,
not authenticated identities. Exact-ID lookup is supported; natural-language issue-only lookup asks for a ticket ID.

## Verification and evaluation demonstration

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe scripts/smoke_test_llm.py
.\.venv\Scripts\python.exe scripts/smoke_test_agent.py
# Optional interactive terminal client:
.\.venv\Scripts\python.exe scripts/chat_cli.py
```

The automated suite currently has 55 cases and uses temporary databases plus rules/mocked providers. It covers tool facts,
multi-turn validation/editing/confirmation, cancellations, duplicates, concurrent creation, malformed data, failures, and UI behavior.
It does not prove model accuracy. The routing smoke asserts nine real-model decisions; the agent smoke runs all three tools,
editing, confirmation, and duplicate checks against a temporary database. Both exit unsuccessfully on a failed assertion;
do not run Python with `-O`, which disables assertions used by the full-agent smoke.

For a 5-7 minute presentation: show the architecture; demonstrate KB retrieval; look up TCK-1002; create/edit/confirm a
new request across turns; show a duplicate or invalid ID; reset chat and show that the saved ticket still exists.
Explain model decisions, Python safeguards, memory lifetime, and limitations while showing the trace.

Use the [timed evaluation demo script](docs/IIT_Patna_Batch2_Orbit_KrishnaDatta_RadhaKrishna_Demo_Script.md) for a 6-minute-40-second presentation, with exact prompts,
spoken narration, a separate demo database, failure-test evidence and evaluator questions.

Prepare a separate demo database so repeated demonstrations do not accumulate duplicate test issues:

```powershell
# Choose a NEW filename for a clean demo; this does not erase the normal database.
$env:DATABASE_PATH = './data/demo-evaluation.db'
.\.venv\Scripts\python.exe scripts/seed_database.py
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8503
# After stopping the demo, remove the process-level override:
Remove-Item Env:DATABASE_PATH
```

If that demo file already exists, seeding preserves it. Use another new filename for a fresh run. Never delete your normal
database to prepare a presentation. Actual results and scope of verification are recorded in [docs/validation.md](docs/validation.md).

The [GitHub fresh-clone verification report](docs/github-clone-verification.md) records a successful installation
from this repository in a new isolated environment: 55 automated tests, nine real Ollama routes, all three tools,
and a running application walkthrough covering editing, confirmation and persistence. Python and local Ollama were
already installed; this does not claim a clean-machine or cross-platform certification. The earlier
[source-copy rehearsal](docs/clean-install-rehearsal.md) is retained as historical evidence.

## Design decisions and limitations

- **Controlled model boundary:** Ollama returns a schema-constrained decision, validated by Pydantic. Python owns tool execution
  and writes; schema validity still does not guarantee the correct intent. Nine routing cases are a regression check, not a benchmark.
- **Simple retrieval:** article keywords, titles and content are scored locally. No vector store, embeddings, advanced RAG or generated article rewrite is used.
- **Local persistence:** SQLite transactions use `BEGIN IMMEDIATE`, recheck employee existence and duplicates, and generate the next ID before insert.
  Connection cleanup is explicit. Startup seeding is idempotent; it does not reset records.
- **Duplicate heuristic:** compare the same employee's active tickets using exact descriptions, compatible device/topic plus problem type, or strong
  token overlap. Different explicit asset IDs/floors are excluded. Generic VPN/network failures can match existing connectivity issues.
  Heuristics can still over- or under-match; there is no full request-ID idempotency protocol.
- **Three storage lifetimes:** displayed history lives in Streamlit session state; workflow fields/messages live in an in-memory
  checkpoint keyed by thread ID; ticket rows live in SQLite. Reset clears the first two. Restart loses chat state but retains tickets.
- **Honest failures:** malformed knowledge records and database failures return errors. Unexpected workflow failures do not establish
  whether an operation committed; inspect tickets before retrying. The ticket-list tool distinguishes `tool_error` from an empty list.
- **Demo access rules:** no production authentication, authorization boundary, or real enterprise integration is implemented. All ticket
  rows are visible in the demo list. Remembered employee checks during lookup are not proof of identity.
- **Bounded conversation:** edit a pending request explicitly, or cancel/reset before switching to unrelated work. General conversational
  recall, durable chat history, ticket updates, attachments and autonomous remediation are outside this version.
- **Submission status:** local functionality is implemented. The captioned video and presentation are available in the evaluation materials.
  Learner explanation and the programme's final submission remain hand-in tasks. No cloud deployment is required for the documented local path.
