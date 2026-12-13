"""Streamlit chat UI. Displayed history (st.session_state.history) is separate from LangGraph workflow state."""
import logging

import streamlit as st

from src.config import Settings
from src.graph import Assistant

st.set_page_config(page_title="Orbit • AI Operations Assistant", page_icon="◈", layout="wide")
log = logging.getLogger("orbit.ui")


def queue_message(text):
    st.session_state.queued = text

if "assistant" not in st.session_state:
    try:
        st.session_state.assistant = Assistant(Settings.from_env())
    except Exception as error:
        log.error("startup_error=%s", type(error).__name__)
        st.error("Orbit could not start. Check the configuration and local data files, then reload the page.")
        st.stop()
    st.session_state.thread_id = Assistant.new_thread()
    st.session_state.history = []
A, tid = st.session_state.assistant, st.session_state.thread_id

with st.sidebar:
    st.title("◈ orbit.")
    st.caption("IT, simplified · IIT Patna Capstone Project 03 · fictional demo data")
    if st.button("↻ New conversation", width="stretch"):
        st.session_state.thread_id = A.reset(tid)
        st.session_state.history = []
        st.session_state.pop("queued", None)
        st.rerun()
    st.subheader("Try")
    for p in ["How do I reset my VPN password?", "What is the status of TCK-1002?", "Please raise a support ticket"]:
        if st.button(p, width="stretch"):
            st.session_state.queued = p
    s = A.state(tid)
    st.subheader("Session context")
    st.write(f"Employee: **{s.get('employee_id') or '—'}**")
    st.write(f"Pending: **{s.get('pending_action') or '—'}**")
    st.write(f"Last ticket: **{s.get('last_ticket_id') or '—'}**")
    st.subheader("Intent engine")
    src = A.llm.last_source
    (st.warning if src.startswith("RULES-FALLBACK") else st.info)(src)
    st.caption("Tickets persist in SQLite; resetting the chat never deletes them.")

st.header("Orbit Assistant")
st.caption("Demo mode · fictional data · you approve every new ticket. Demo employees: EMP1024, EMP1025, EMP1026")
if not st.session_state.history:
    st.session_state.history.append({"role": "assistant", "content": "Hi, I'm Orbit, your IT sidekick. I can find an answer, "
        "check a ticket, or create a support request. What can I help with?", "sources": [], "trace": []})

for m in st.session_state.history:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])
        if m.get("sources"):
            st.caption("Source: " + ", ".join(m["sources"]))
        if m.get("trace"):
            with st.expander("Behind the answer"):
                for t in m["trace"]:
                    st.write("• " + t)
        if m.get("error"):
            st.error("The requested operation did not complete normally. See the response above before retrying.")

s = A.state(tid)
if s.get("awaiting_confirmation"):
    with st.container(border=True):
        st.caption("Review the ticket details above. Editing requires a fresh confirmation.")
        review = s.get("review_id", "pending")
        confirm_col, edit_col, cancel_col = st.columns(3)
        confirm_col.button("Confirm ticket", key=f"confirm_{review}", type="primary", on_click=queue_message, args=("yes",))
        edit_col.button("Edit ticket", key=f"edit_{review}", on_click=queue_message, args=("edit",))
        cancel_col.button("Cancel ticket", key=f"cancel_{review}", on_click=queue_message, args=("no",))
elif s.get("editing_ticket"):
    with st.form("edit_ticket_form"):
        st.subheader("Edit pending ticket")
        employee = st.text_input("Employee ID", value=s.get("employee_id") or "", key="edit_employee")
        categories = ["Network", "Hardware", "Software", "Other"]
        current = s.get("category") if s.get("category") in categories else "Other"
        category = st.selectbox("Category", categories, index=categories.index(current), key="edit_category")
        issue = st.text_area("Issue description", value=s.get("issue_description") or "", max_chars=500, key="edit_issue")
        if st.form_submit_button("Review changes"):
            queue_message(f"Employee: {employee}\nCategory: {category}\nIssue: {issue}")
    st.button("Cancel ticket", key="cancel_edit", on_click=queue_message, args=("no",))

prompt = st.chat_input("Ask about an IT issue, or enter a ticket ID…", key="chat", max_chars=2000)
text = st.session_state.pop("queued", None) or prompt
if text:
    st.session_state.history.append({"role": "user", "content": text})
    try:
        with st.spinner("Checking your request…"):
            out = A.chat(tid, text)
    except Exception as error:
        log.error("workflow_error=%s", type(error).__name__)
        out = {"response": "The workflow failed. I can't confirm the outcome. Check the ticket list before "
                           "retrying, or start a new conversation.", "error": type(error).__name__, "sources": [], "trace": []}
    st.session_state.history.append({"role": "assistant", "content": out["response"],
                                     "sources": out.get("sources", []), "trace": out.get("trace", []), "error": out.get("error")})
    st.rerun()

with st.expander("Demo tickets (live from SQLite)"):
    result = A.store.list_tickets()
    if result["status"] == "tool_error":
        st.error("The ticket database is unavailable. This is an error, not an empty ticket list.")
    else:
        st.dataframe(result["tickets"], width="stretch", hide_index=True,
                     alt="Stored support tickets for all fictional demo employees, with their current statuses.")
