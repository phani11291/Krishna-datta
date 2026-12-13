# IIT Patna final evaluation: Orbit demo script

Target: **6 minutes 40 seconds**, including short model-response pauses. Rehearse once on the presentation machine;
local inference speed varies. Spoken sections are presenter text; actions and prompts are stage directions.

Project: **Project 3 - AI Operations Assistant Using Agentic AI**.
Repository: https://github.com/phani11291/Krishna-datta

## Before recording or presenting (outside the timed demo)

Use the project directory containing `app.py`, with the repaired `.venv`. Keep three tabs ready:
the [architecture diagram](architecture.svg), the demo app, and the verification report/test terminal.
Avoid showing `.env`, personal folders, credentials or unrelated applications on the recording.

Run in a **new PowerShell window** from the project directory:

```powershell
$env:LLM_PROVIDER = 'ollama'
$env:OLLAMA_BASE_URL = 'http://localhost:11434'
$env:OLLAMA_MODEL = 'qwen2.5:3b'
ollama list
```

If needed, start Ollama before the presentation. Download the model beforehand if it is absent.
Run the routing smoke once to warm the model and verify actual inference:

```powershell
.\.venv\Scripts\python.exe -X utf8 scripts/smoke_test_llm.py
.\.venv\Scripts\python.exe -X utf8 scripts/smoke_test_agent.py
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider
.\.venv\Scripts\python.exe -m pip check
```

Expected: 9/9 real-model routes, full-agent PASS, 55 tests passed, no broken requirements.
The smoke agent writes to a temporary database. If these checks fail, resolve the failure before recording;
do not describe a RULES-FALLBACK response as real Ollama inference.

Prepare a focused failure-test terminal too; this is an isolated test demonstration, not a live service outage:

```powershell
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider tests/test_llm.py::test_fallback_is_visible_when_ollama_down tests/test_tools.py::test_db_failure_reports_tool_error tests/test_regressions.py::test_malformed_kb_returns_tool_error
```

Create a fresh demo database, leaving the normal app/database untouched. The timestamp makes each rehearsal independent:

```powershell
$demoStamp = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
$env:DATABASE_PATH = "./data/demo-evaluation-$demoStamp.db"
.\.venv\Scripts\python.exe scripts/seed_database.py
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8503 --server.headless true --browser.gatherUsageStats false
```

Open http://127.0.0.1:8503. Use another free port if 8503 is occupied. Leave the terminal running.
Verify **four** seed tickets before recording. A fresh database makes the created ID below **TCK-1005**.
If repeating the demonstration, restart with a new timestamped database. New conversation clears chat, not saved tickets.
Do not delete the existing database or stop the user's normal app on port 8502.

## 0:00-0:35 | Introduce the problem and goal

**Show:** Orbit home screen with four seed tickets.

**Say:**

“Hello, we are Nori Venkata Phani Krishna Datta and Renduchintala Venkata Radha Krishna. Our project is Orbit, an AI Operations Assistant for IT support.
Employees can ask for documented help, check an existing ticket, or raise a new request in one conversation.
The goal is to reduce repeated information gathering while keeping results traceable and ticket creation under user control.
This demonstration uses fictional employees, articles and tickets.”

## 0:35-1:25 | Explain the architecture and Ollama

**Show:** `docs/architecture.svg`. Point from interface to workflow, model and tools.

**Say:**

“Streamlit provides the chat interface. LangGraph manages the workflow and information retained across turns.
Ollama runs the qwen2.5 three-billion-parameter model locally. When interpretation is needed, Python sends a request
to Ollama’s local chat endpoint. The model proposes an intent and category in structured JSON, which Pydantic validates.

Python then selects and executes the allowed tool. It controls employee validation, duplicate checks and confirmation.
The model does not execute SQL or approve a ticket. Explicit ticket IDs and confirmation replies use deterministic rules.
Knowledge is stored in JSON, and tickets are stored in SQLite. Chat memory is temporary; saved tickets persist.”

**Presenter cue:** The visible trace is an execution record, not the model's private reasoning.
This implementation uses model-assisted routing, not native Ollama tool calls or an unrestricted autonomous planner.

## 1:25-2:00 | Tool 1: knowledge search

**Action:** Return to the demo app. Enter:

```text
How do I reset my VPN password?
```

**Show:** Answer, source KB-001 (KB-007 may also appear), and the intent-engine trace.

**Say:**

“This is the knowledge-search tool. Orbit retrieves existing instructions from the local article collection and shows
the source IDs. The trace should show LLM: ollama/qwen2.5:3b, demonstrating real local inference.
The answer comes from stored guidance. Retrieval uses weighted keyword matching; this version does not use a vector database.”

**Expected:** No change to the four-ticket count. If the trace shows RULES-FALLBACK, diagnose it before claiming Ollama success.

## 2:00-2:30 | Tool 2: ticket lookup

**Action:** Enter:

```text
What is the status of TCK-1002?
```

**Say:**

“The second tool reads an exact ticket from SQLite. TCK-1002 is in progress and concerns intermittent VPN drops.
These details come from the stored row. Because the message contains an explicit ticket ID, Python routes this request
directly without an unnecessary model call.”

**Expected:** TCK-1002, IN PROGRESS, Network, EMP1024. Stored status is `IN_PROGRESS`; the UI displays a space.

## 2:30-4:00 | Tool 3: multi-turn creation, editing and confirmation

**Action:** Enter:

```text
I have a monitor issue, screen flickers
```

**Expected:** Orbit requests an employee ID.

**Say:**

“Orbit has identified a creation request, but the employee ID is missing. It asks for that field and retains the issue.”

**Action:** Enter:

```text
EMP1026
```

**Expected:** Review with Hardware category; ticket count remains four.

**Say:**

“The review combines details from both messages. Nothing has been saved yet.”

**Action:** Click **Edit ticket**. Keep employee EMP1026 and category Hardware. Set Issue description to:

```text
My keyboard disconnects during calls
```

Click **Review changes**. Point to the changed issue and unchanged four-ticket count.

**Say:**

“Editing invalidates the previous review. Orbit validates the corrected details and checks for duplicates again,
then asks for a fresh confirmation.”

**Action:** Click **Confirm ticket**.

**Expected:** TCK-1005 / OPEN; count becomes five.

**Say:**

“Only now does the creation tool write to SQLite. The transaction rechecks employee existence and duplicates before saving.
The returned ticket ID and status come from the stored result.”

**Action:** Click **New conversation**, then enter:

```text
What is the status of TCK-1005?
```

**Say:**

“Reset clears the conversation, but this ticket still exists because it is stored in SQLite.”

## 4:00-4:40 | Duplicate detection

**Action:** Click **New conversation**. Enter:

```text
My VPN isn't working; please raise a ticket.
```

If asked for an employee ID, enter:

```text
EMP1024
```

**Expected:** Existing active TCK-1002; no new ticket. Count remains five.

**Say:**

“This employee already has an active VPN connectivity request. Orbit returns TCK-1002 instead of creating another row.
Matching considers the employee, active status, issue wording and problem type. It also distinguishes explicit asset IDs.
This is a heuristic, so it can still miss or incorrectly match some cases.”

## 4:40-5:45 | Invalid inputs and service failures

**Action:** Click **New conversation**, then enter:

```text
What is the status of TCK-9999?
```

**Expected:** Explicit not-found response.

**Say:**

“An unknown ticket produces a not-found response instead of an invented status.”

**Action:** Click **New conversation**. Enter:

```text
I have a monitor issue, screen flickers
```

Then enter:

```text
EMP9999
```

**Expected:** Unknown employee rejected; no insert. Enter `no` to cancel the pending flow.

**Say:**

“An unknown employee is rejected while the issue is retained. Validation failures do not create tickets.
These are expected input problems. Service failures are handled separately.”

**Show:** The focused failure-test command and its successful output prepared before the recording.

**Say:**

“These isolated tests exercise unavailable Ollama, database failure and malformed knowledge data.
Ollama failures produce a visible rules-fallback label. Data failures report errors rather than fabricated success.
If an unexpected failure leaves a write outcome uncertain, the user should inspect tickets before retrying.”

**Presenter cue:** Clearly identify prepared test output as test evidence. Do not claim that the live UI just experienced
a database or model outage. There is no need to stop Ollama, lock the main database, or corrupt files for this presentation.

## 5:45-6:40 | Verification, limitations and conclusion

**Show:** [GitHub clone verification report](github-clone-verification.md), then the repository page.

**Say:**

“The project is published on GitHub with setup instructions, architecture diagrams and locked dependencies.
A fresh clone passed 55 automated tests, nine real Ollama routing checks, and the end-to-end three-tool workflow.
The running application was also checked for editing, confirmation and persistence.
This verification used an existing Python and Ollama installation on Windows.

This is a local evaluation prototype. Employee IDs are demo identifiers, not authentication.
Chat history is not durable, duplicate matching is heuristic, and knowledge retrieval is keyword based.
Nine routing checks demonstrate those cases, not general model accuracy.

Orbit demonstrates local language understanding connected to controlled tools: retrieve guidance, read tickets and create
reviewed requests, with traceable results and explicit failure handling. Thank you.”

## Timing and recovery cues

- If model responses are slow, explain the pending step while waiting. Keep the complete presentation within seven minutes
  by shortening the introduction and closing explanation; preserve all three tools, confirmation, duplicates and errors.
- Do not spend recording time downloading packages, pulling the model or running the complete suite. Prepare evidence beforehand.
- If a different ticket ID is generated, use the actual returned ID for persistence lookup. A fresh four-seed database should yield TCK-1005.
- If creation unexpectedly reports a duplicate, check that you launched the new demo database; do not erase the normal store.
- If a tool fails live, acknowledge the observed failure. Acknowledge any prerecorded segment or prepared evidence you show afterward.

After the demonstration, stop only the demo server with Ctrl+C. Close the dedicated PowerShell window to discard its
process-level configuration overrides. Keep the demo database if you want to retain the recorded ticket as evidence.

## Short answers for evaluator questions

| Question | Suggested answer |
| --- | --- |
| Why Ollama? | Local inference without a hosted API key for the demonstrated path. Model files must be downloaded first, and latency depends on the machine. |
| Why LangGraph? | Explicit workflow nodes, conditional routing and per-thread state make multi-turn validation and review understandable. |
| What makes this agentic? | It interprets a request, chooses an allowed operation, retains missing fields and invokes tools within a controlled workflow. It is not an unrestricted planner. |
| Where is memory stored? | Display history in Streamlit session state, workflow checkpoints in in-memory MemorySaver, durable tickets in SQLite. |
| Can the model create arbitrary tickets? | Python validates fields and employee existence, checks duplicates and requires explicit confirmation before the database write. |
| Is this RAG? | It retrieves local knowledge, but uses keyword scoring and stored responses; there are no embeddings or vector-store retrieval. |
| Is this production ready? | It is an evaluated local prototype. Production would require authentication, authorization, deployment controls, monitoring and stronger operational guarantees. |
| What would you improve next? | Measure routing and duplicate performance on more examples, add authenticated access, and introduce durable conversation storage if required. |
