# GitHub fresh-clone verification

The report below records the original tested commit and layout. The repository now keeps the project in
`Orbit – AI Operations Assistant Using Agentic AI`. Follow the current README's clone and change-directory commands.
After reorganization, the 55 application tests passed from the new source location.

Date: 13 December 2026. Result: **PASS** on Windows with local Ollama.

Repository: [phani11291/Krishna-datta](https://github.com/phani11291/Krishna-datta).
Tested application commit: `89ecb92d1eba57a8cd65032e2b7393b22980b88a`.
The verification report and its documentation links were published afterward; application code and dependencies were unchanged.

## Installation scope

The repository was cloned from GitHub into a new directory. Before installation, the clone contained no `.venv`, `.env`,
or SQLite database. A fresh Python 3.13.15 virtual environment was created inside the clone. Dependencies were installed
from its committed `requirements-lock.txt`, and `.env` was copied from its committed `.env.example`.
Inherited provider, tracing and Python-path overrides were removed from the test processes. Isolation checks confirmed
a separate Python environment, disabled user-site packages, and imports from the clone's own environment.

The existing Python installation and running Ollama `qwen2.5:3b` were prerequisites. Pip could reuse cached wheels.
This verifies a fresh GitHub clone installation on this Windows machine; it does not establish a virgin-machine,
offline, Linux/macOS, hosted-provider, or fresh model-download result.

## Results

| Check | Observed result |
| --- | --- |
| Clone GitHub main | Matched the application commit above |
| Create environment and install locked dependencies | PASS |
| First database seed | 3 employees, 4 tickets |
| Repeat seed | 0 new employees, 0 new tickets |
| `python -m pytest -q -p no:cacheprovider` | **55 passed** |
| `python -m pip check` | No broken requirements found |
| `python scripts/smoke_test_llm.py` | **9/9** correct routes, real Ollama without fallback |
| `python scripts/smoke_test_agent.py` | PASS: all three tools, multi-turn editing, confirmation, stored row, duplicate prevention |
| Seed store after smoke tests | Still exactly 4 tickets; smoke writes used temporary databases |
| Running Streamlit app, separate localhost port | Ready; real Ollama engine reported |
| Knowledge question | Source-backed KB-001 answer |
| Lookup TCK-1002 | Stored IN PROGRESS status |
| Monitor issue followed by EMP1026 | Retained issue and opened review without saving |
| Edit description and review | Updated review; still 4 tickets |
| Confirm | One insert: TCK-1005 / OPEN; 5 tickets |
| Reset conversation, then look up TCK-1005 | Persisted description included asset GITHUB1312 |
| Unknown TCK-9999 | Explicit not-found response |
| Server log and cleanup | No traceback or deprecated-width warning; rehearsal server stopped |

The running application was exercised through Streamlit's local agent API, enabled only for the rehearsal process.
This verifies behavior, not rendered appearance or accessibility certification. Native labeled inputs, a descriptive page
and chat prompt, meaningful dataframe alt text, text statuses, and visible error messages were reviewed in source.

The external walkthrough runner initially stopped while printing the reset button's Unicode label to a Windows console,
after confirmation had succeeded. Its output encoding was corrected, the rehearsal server was restarted, and reset,
persisted lookup and not-found checks passed against the same clone database. No application change was required.

The rehearsal used only the clone's database. The original project's existing five-ticket database was not used for
rehearsal writes. The original running agent was not restarted. Local logs, receipts and runtime snapshots remain in
the separate `orbit-github-fresh-clone-20261213` workspace directory; they are not required application files.

## Publication and hand-in status

The repository includes the README, architecture diagrams, source, tests, scripts, locked dependencies and fictional
JSON seed records. Virtual environments, local `.env`, SQLite databases, caches and logs are excluded. The staged files
were reviewed for prohibited artifacts and common credential patterns before publication; pattern checks are not a
universal secret detector.

GitHub publication and the clone installation check are complete. Remaining hand-in work is to record the demonstration
video or rehearse the required live presentation, and practise explaining the architecture, model boundary, tool validation,
confirmation, memory lifetimes, duplicate heuristic and error behavior. Follow the programme's submission instructions
for uploading the repository link and presentation material. Advanced RAG, cloud hosting and multi-agent features are outside
the documented local project scope.
