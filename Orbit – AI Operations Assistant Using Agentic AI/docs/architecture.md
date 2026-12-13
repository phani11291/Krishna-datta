# Orbit architecture

![Component architecture and ticket review lifecycle](architecture.svg)

[PNG export](architecture.png) · [Exact executable graph source](architecture.mmd) · [README](../README.md)

## Components and boundaries

| Component | Code | Responsibility |
| --- | --- | --- |
| Streamlit UI | `app.py` | Display history, source IDs, trace, errors, and Confirm/Edit/Cancel; pass messages with a thread ID |
| Assistant facade | `src/graph.py: Assistant` | Initialize store/router/graph, invoke a turn, inspect state, reset conversation |
| Workflow | `src/graph.py: build_graph` | Intake and conditional routing to knowledge, lookup, creation, confirmation, edit, cancellation or clarification |
| Model adapter | `src/llm.py: LLMRouter` | HTTP call to local Ollama by default; validate intent/category; report fallback honestly |
| Validation | `src/models.py` | Pydantic contracts for decisions, requests and knowledge records; TypedDict describes graph state |
| Tools/store | `src/tools.py: Store` | Local weighted keyword search, SQLite reads/writes, employee and duplicate checks |
| Configuration | `src/config.py` | Optional `.env`, process variables and project-relative data paths |

Ollama receives instructions, fixed examples and the current message, plus a pending-action hint where applicable.
It does not receive unrestricted database access or execute arbitrary functions. Explicit IDs and confirmation replies
are handled by Python. Optional hosted adapters exist but the documented evaluation path uses local `qwen2.5:3b`.

## Actual LangGraph nodes and edges

This diagram follows the registered nodes in `build_graph`. Internal validation/review steps live inside `create`; they
are not separate registered graph nodes. Each turn ends after `respond`. A user's later yes/edit/no arrives through
`intake` on the next invocation with the same thread ID.

```mermaid
flowchart TD
    start([START]) --> intake
    intake -->|knowledge| knowledge
    intake -->|lookup| lookup
    intake -->|create or corrected details| create
    intake -->|confirm or unclear confirmation| confirm
    intake -->|edit| edit
    intake -->|decline or cancel| cancel
    intake -->|clarify| clarify
    knowledge --> respond
    lookup --> respond
    create --> respond
    confirm --> respond
    edit --> respond
    cancel --> respond
    clarify --> respond
    respond --> finish([END])
```

The `.mmd` file is exported from `Assistant.graph.get_graph().draw_mermaid()` so evaluators can also inspect the
library-generated graph, including its start/end nodes. The SVG is a component/lifecycle overview, not a claim that
each internal validation step is a registered node.

## Ticket creation across turns

1. `intake` chooses create and `create` extracts/retains issue details and employee ID.
2. Missing/invalid data returns a focused question; no write happens. The next message resumes the same thread.
3. `create` validates the employee and input contract, checks active duplicates, and builds a review with a new review ID.
4. `edit` invalidates approval. Text corrections and the UI edit form both pass through validation/duplicate checks again.
5. Only an explicit confirmation of a pending review routes to `confirm`, which calls `Store.create_ticket`.
6. Creation revalidates input, begins a SQLite write transaction, checks employee existence and duplicates again, inserts,
   commits, and returns the stored ID/status. Cancellation performs no insert.

## Memory and persistence

| Store | Contents | Reset/restart behaviour |
| --- | --- | --- |
| Streamlit session state | Display history, Assistant object, current thread ID | Cleared by New conversation; not a durable store |
| LangGraph MemorySaver | Messages, employee, issue/category, pending action, review/confirmation flags, result and trace | Per-thread, in memory; reset removes that thread; process restart loses checkpoints |
| SQLite database | Fictional employees and durable tickets | Survives chat reset/restart; seeding does not erase rows |
| JSON files | Seed inputs and documented knowledge | Version-controlled reproducible input; validated on knowledge retrieval |

## Failure and evidence paths

Bad model output or network failure yields a labeled rule fallback. Malformed articles return a tool error. Node and
UI exception boundaries report failures without inventing results. Database-list errors are explicit, distinct from
no rows. Connection contexts close on success and failure; unexpected outcomes require inspecting tickets before retrying.

The visible trace names executed steps; it is not private model reasoning. Knowledge answers cite article IDs. Ticket
answers use stored fields. See [validation evidence](validation.md) for completed tests and their limits.
