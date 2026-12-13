# Reliability fixes: validation record

For the latest GitHub publication, fresh-clone installation results and submission status, see
[github-clone-verification.md](github-clone-verification.md). The earlier
[source-copy rehearsal](clean-install-rehearsal.md) and historical checks below retain their original scope and environment notes.

Date: 13 December 2026. Project: `orbit-ai-it-support-assistant/orbit`.

## Implemented

- Local Ollama is the default; `auto` remains an explicit opt-in.
- Ollama intent classification uses a Pydantic JSON schema, strict extra-field rejection, few-shot examples, and bounded output.
- Model timeout is configurable through `LLM_TIMEOUT`.
- Routing smoke test asserts every expected route/category and rejects fallback with a nonzero exit status.
- Duplicate matching distinguishes problem kinds instead of blocking all shared-topic requests. Theft, heat, performance,
  password failures, connectivity, and other supported failure types are compared; explicit differing asset IDs/floors are excluded.
- Ticket review supports Confirm/Edit/Cancel in chat and UI. Editing clears approval, allows employee/category/issue changes,
  recomputes category for changed issue text, and creates a fresh review before any write.
- Knowledge records are schema-validated; malformed JSON/records return tool errors.
- Graph node and UI error boundaries report unknown outcomes without fabricated success.
- Listing errors are distinct from empty data. SQLite connection cleanup is deterministic; direct creation also checks employee existence.
- Documentation describes changed behavior and remaining heuristic limitations. Existing ticket data/schema are preserved.

## Checks and results

| Check | Result |
| --- | --- |
| `python -m pytest -q -p no:cacheprovider` | **55 passed** (original 27 plus 28 regression cases) |
| `python scripts/smoke_test_llm.py`, with `LLM_PROVIDER=ollama` | **9/9 passed**, real `qwen2.5:3b`; no fallback |
| `python scripts/smoke_test_agent.py`, with `LLM_PROVIDER=ollama` | **Passed**: source-backed KB, exact lookup, missing-field collection, editing, fresh confirmation, stored row, duplicate prevention |
| Running Streamlit 1.68.0 agent API | **Passed**: knowledge, lookup, edit form, review, confirm, cancel; exact row counts checked |
| Mypy (`--follow-imports=silent --ignore-missing-imports --check-untyped-defs`) | **No issues in 9 source files**: src, app, both smoke scripts |
| `python -m pip check` | **No broken requirements found** |
| `python -m compileall -q src app.py scripts` | **Passed** |

The runtime check used a separate database under the workspace's `tmp` directory and a localhost-only server on port 8766.
It used rules for deterministic UI behavior; real-model behavior was independently checked by both Ollama scripts.
The temporary server was stopped after verification. Automated tests and the full-agent smoke use temporary databases.
The project's main ticket database was not used for test writes.

Accessibility review: native labeled controls, descriptive chat input and page title, an explanatory dataframe alt description,
text status indicators, and visible on-page error messages. No custom CSS or theme was introduced. This is not a WCAG certification.

## Environment and limits

Checks ran on installed Python 3.13 with Streamlit 1.68.0, not the copied `.venv`, whose Python 3.11 launcher points to an
unavailable installation. Recreate the environment before relying on that launcher. Streamlit's minimum requirement is now 1.68
to match the width and accessibility APIs used by the UI. Mypy was installed into a temporary tooling directory, not the app environment.

Duplicate matching remains heuristic, and nine routing examples do not establish general model accuracy. Hosted-provider
adapters were covered only by mocks; no hosted API calls or paid-provider tests were performed. Authentication, database migrations,
durable chat history, and full request-ID idempotency are outside this change.

## Environment repair and live walkthrough - 13 December 2026

The copied environment described above has now been repaired. Its old directory was preserved as
`.venv-backup-before-repair`, and a fresh isolated `.venv` was created using Python 3.13.15.
Project requirements were installed and their exact versions saved in `requirements-lock.txt`.

- `.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider`: **55 passed**.
- `.venv\Scripts\python.exe -m pip check`: **No broken requirements found**.
- Started the updated application from the repaired environment at **http://127.0.0.1:8502**, explicitly selecting
  local `ollama/qwen2.5:3b` for this running process. `run_agent.ps1` provides a repeatable project-environment launcher.
- Browser knowledge test returned **KB-001** (with KB-007 related) and confirmed real Ollama routing, without fallback.
- Browser ticket lookup returned stored **TCK-1002 / IN_PROGRESS**.
- Browser creation retained the monitor issue across turns, collected **EMP1026**, opened the edit form, reviewed the
  corrected description, and saved only after the Confirm ticket action.
- The walkthrough intentionally added fictional **TCK-1005 / OPEN** to the project's main database, with description
  `Monitor asset DEMO1312 flickers after waking from sleep`. A subsequent UI lookup returned those stored details.

The updated app is left running for interactive testing. Port 8501 belongs to the earlier application; use port 8502
for this repaired project. The virtual-environment repair did not delete or replace existing ticket records.

## Live duplicate and error-handling checks - 13 December 2026

Executed through the running agent at port 8502, from the repaired virtual environment:

| Scenario | Observed result |
| --- | --- |
| Repeat monitor asset DEMO1312 flickering for EMP1026 | Returned existing TCK-1005; no duplicate created |
| Report a stolen laptop for EMP1024, whose laptop ticket concerns slowness | Reached a new review rather than incorrectly matching TCK-1001; cancelled before saving |
| Look up TCK-9999 | Explicit not-found response; no invented status |
| Report keyboard issue with EMP9999 | Rejected employee and retained issue description |
| Correct employee to EMP1026 | Review retained keyboard description and Hardware category; cancelled before saving |
| Simulate unavailable SQLite using a short-lived exclusive transaction with no writes | Lookup reported database failure; listing displayed an explicit error rather than an empty successful list |
| Release lock and repeat lookup | Returned TCK-1005 / OPEN with the stored monitor description |

The temporary lock was explicitly released and had an automatic 60-second process-exit failsafe. No application configuration
or data files were replaced to simulate the outage. Final read-only verification confirmed **five total tickets** and
**exactly one TCK-1005**. No test in this session created or modified a ticket. The app was left running after recovery.
