# Clean-install rehearsal

**Date:** 13 December 2026. **Result:** PASS for the documented Windows/local-Ollama path.

## What was isolated

A new source-only copy was created outside the project in the workspace's `tmp/orbit-clean-install-r5fokojb` directory.
The copy included 32 source/documentation/configuration/seed files, with a SHA-256 manifest. It did not include the existing
virtual environment, environment backup, `.env`, SQLite databases, caches, or logs. A new `.venv` was created using Python 3.13.15.

Dependencies were installed from the copied `requirements-lock.txt`; `.env` was created from the copied `.env.example`.
Inherited application/provider variables, Python path overrides, and tracing-related provider settings were removed from the
rehearsal processes. The app used its documented local Ollama default. Isolation checks verified a distinct `sys.prefix`,
disabled user-site packages, and Streamlit/Pydantic imports from the new environment.

This was a clean source-copy installation on the existing Windows machine, not a GitHub clone or a virgin-machine test.
Python and an already installed/running Ollama `qwen2.5:3b` were prerequisites. Pip reused cached wheels where available;
this does not demonstrate an offline installation or a fresh model download. Linux/macOS and hosted providers were not tested.

## Setup and command results

Commands below ran from the copied project with its own `.venv\Scripts\python.exe`.

| Step | Result |
| --- | --- |
| Create a new virtual environment | PASS; Python 3.13.15, no system/user-site dependency reuse |
| `-m pip install -r requirements-lock.txt` | PASS; all locked packages installed |
| Copy `.env.example` to `.env` | PASS; no existing credentials/configuration copied |
| `scripts/seed_database.py` | PASS; 3 employees and 4 tickets created |
| Run the seed command again | PASS; 0 new employees and 0 new tickets |
| `-m pytest -q -p no:cacheprovider` | **55 passed** |
| `-m pip check` | **No broken requirements found** |
| `scripts/smoke_test_llm.py` | **9/9 real-model routing cases passed**; Ollama, no fallback |
| `scripts/smoke_test_agent.py` | PASS; three tools, multi-turn editing, fresh confirmation, stored result, duplicate protection |
| Inspect the copied seed database after smoke scripts | PASS; still exactly 4 seed tickets; agent-smoke writes used a temporary database |

Verified versions: Streamlit 1.68.0, LangGraph 1.3.3, Pydantic 2.14.4, pytest 9.2.0. Full dependency versions are in the lock file.

## Running application verification

The copied environment launched Streamlit on `127.0.0.1:8767`, separate from the user's existing app on port 8502.
The runtime was driven through Streamlit 1.68's local agent API, enabled only on the test process command line.
The protocol was read from that server's OpenAPI document. No application code or persistent server configuration was changed.

| Scenario | Result |
| --- | --- |
| Initial application load | Ready; 4 seed tickets displayed |
| VPN reset question | KB-001 with source; actual Ollama engine reported |
| TCK-1002 lookup | Exact stored IN PROGRESS status |
| Monitor issue without employee ID | Asked for ID and retained the issue |
| EMP1026 follow-up | Review shown; still 4 tickets |
| Edit button and form | Employee/category/description fields available |
| Review changed description | Fresh review; still 4 tickets |
| Confirm ticket | Exactly one row inserted; TCK-1005 / OPEN; 5 tickets total |
| New conversation | Chat cleared; 5 stored tickets retained |
| Lookup created ticket | Stored `Monitor asset CLEAN1312 flickers after waking` returned |
| Unknown TCK-9999 | Explicit not-found response |

The runtime's single created row exists only in the copied rehearsal database. The project's original ticket store was
not used for rehearsal writes. The temporary runtime process was terminated after testing. Its server log contained no
traceback or deprecated-width warning. This test checks application behavior; it is not a visual or accessibility certification.

## Evidence and documentation checks

The local rehearsal directory retains `manifest.json`, `receipt.json`, package/test/smoke logs, runtime snapshots, the
server OpenAPI description, and `runtime-result.json`. These are local audit artifacts outside the submission source folder;
the evidence directory and its environment/database are not required to run the submitted project.

README relative file links were checked, the architecture SVG was parsed as XML, and the SVG/PNG diagram was visually
inspected. `architecture.mmd` was exported from the actual compiled LangGraph. No application source changes were needed
to pass the rehearsal; this report and the README evidence link were added after the source copy was made.

## Still pending for hand-in

1. Create/publish the GitHub repository, review its tracked contents, and add the real repository URL to the README.
   This source copy is not currently a Git repository; no remote publication was performed during rehearsal.
2. Record a demonstration video **or** arrange and rehearse the live evaluation. The README contains a suggested 5-7 minute
   sequence; confirm the format required by the programme's actual submission process.
3. Practise explaining model selection versus Python control, LangGraph state/edges, memory lifetime, duplicate limitations,
   transaction behavior, and graceful failures. Local test results do not establish learner understanding or certification.

After GitHub publication, a clone-based setup check should confirm the committed files reproduce this source-copy result.
Advanced RAG, multi-agent workflows, production authentication, and cloud hosting are not prerequisites for the current local scope.
