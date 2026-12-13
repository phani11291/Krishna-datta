"""LangGraph workflow: intake -> conditional route -> tool node -> respond.
Validation, duplicate checks, confirmation and DB writes are plain Python in the nodes."""
import logging
import re
import uuid
from typing import Any

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from pydantic import ValidationError

from .config import Settings
from .llm import LLMRouter, guess_category
from .models import CreateTicketRequest, SupportState
from .tools import Store

log = logging.getLogger("orbit.graph")
YES = re.compile(r"^\s*(yes|y|yep|yeah|confirm|confirmed|ok|okay|sure|go ahead|create|confirm (&|and) create)\W*$", re.I)
NO = re.compile(r"^\s*(no|n|nope|cancel|stop|decline|don'?t|do not)\W*$", re.I)
EMP = re.compile(r"\bEMP\d{4}\b", re.I)
TCK = re.compile(r"\bTCK-\d+\b", re.I)
GENERIC = re.compile(r"^\W*(please\s+)?(can you\s+)?(raise|create|log|open|file|submit)\s+(me\s+)?(a|an|new)?\s*(new\s+)?"
                     r"(support\s+)?(ticket|request|incident)\W*$", re.I)
TAIL = re.compile(r"[;,.]?\s*(please\s+)?(raise|create|log)\b.*ticket.*$", re.I)
CLEAR = {"pending_action": None, "awaiting_confirmation": False, "issue_description": None, "category": None}
CLEAR.update(editing_ticket=False, review_id=None)
EDIT = re.compile(r"^\s*(edit|edit (?:ticket|details)|change details)\W*$", re.I)
EDIT_START = re.compile(r"^\s*(edit|change|update|correct|actually|instead|employee|category|issue|description|my|i have)\b", re.I)
CATEGORIES = {"Network", "Hardware", "Software", "Other"}


def ticket_edits(text: str) -> dict:
    """Parse explicit fields or a revised description; never performs a write."""
    labelled = re.findall(r"(?im)^(employee(?: id)?|category|issue|description)\s*:\s*([^\n]*)", text)
    edits = {}
    if labelled:
        for field, value in labelled:
            key = "employee_id" if field.lower().startswith("employee") else "issue_description" if field.lower() in {"issue", "description"} else "category"
            edits[key] = value.strip()
        issue = re.search(r"(?ims)^(?:issue|description)\s*:\s*(.*)\Z", text)
        if issue:
            edits["issue_description"] = issue[1].strip()
        return edits
    field = re.match(r"(?is)^\s*(?:(?:edit|change|update|correct)\s+(?:the\s+)?)?"
                     r"(employee(?: id)?|category|issue|description)(?:\s*:\s*|\s+(?:to\s+|is\s+)?)(.+)$", text)
    if field:
        key = "employee_id" if field[1].lower().startswith("employee") else "category" if field[1].lower() == "category" else "issue_description"
        return {key: field[2].strip()}
    if text.strip().capitalize() in CATEGORIES:
        return {"category": text.strip().capitalize()}
    m = EMP.search(text)
    if m:
        edits["employee_id"] = m.group().upper()
    candidate = EMP.sub("", text).strip(" ,.;:-")
    candidate = re.sub(r"(?i)^\s*(?:actually[, ]+|instead[, ]+|edit\s*:?\s*)", "", candidate)
    if candidate and not GENERIC.match(candidate):
        edits["issue_description"] = candidate
    return edits


def extract_issue(text: str):
    t = EMP.sub("", text).strip(" ,.;:-")
    if GENERIC.match(t):
        return None
    cleaned = TAIL.sub("", t).strip(" ,.;:-")
    t = cleaned if len(cleaned) >= 8 else t
    return t if len(t) >= 8 else None


def fmt_ticket(t) -> str:
    return (f"**{t.ticket_id}** — status **{t.status.replace('_', ' ')}**\n\n"
            f"{t.summary}\n\nCategory: {t.category} · Employee: {t.employee_id} · Created: {t.created_at}")


def build_graph(s: Settings, store: Store, llm: LLMRouter):
    def intake(st):
        text = (st.get("user_input") or "").strip()
        upd: dict[str, Any] = {"response": "", "sources": [], "tool_result": None, "error": None, "trace": []}
        pend = st.get("pending_action")
        if st.get("awaiting_confirmation"):
            if YES.match(text):
                intent = "confirm"
            elif NO.match(text):
                intent = "decline"
            elif EDIT.match(text):
                intent = "edit"
            elif EDIT_START.match(text) or EMP.search(text) or text.capitalize() in CATEGORIES:
                intent = "create"
                upd.update(editing_ticket=True, awaiting_confirmation=False, review_id=None)
            else:
                intent = "confirm_unclear"
            src = "Python rule: confirmation reply"
        elif pend == "create" and NO.match(text):
            intent, src = "cancel", "Python rule: cancel word"
        elif pend == "create" and EDIT.match(text):
            intent, src = "edit", "Python rule: edit pending request"
        elif pend == "create" and st.get("editing_ticket") and (YES.match(text) or EDIT.match(text)):
            intent, src = "edit", "Python rule: corrected details required before review"
        elif TCK.search(text):
            intent, src = "lookup", "Python rule: ticket ID pattern"
        elif pend == "create" and (EMP.search(text) or not st.get("issue_description") or st.get("editing_ticket") or EDIT_START.match(text) or text.capitalize() in CATEGORIES):
            intent, src = "create", "Python rule: continuing ticket creation"
        else:
            d, src = llm.classify(text, pend)
            intent = d.intent
            if d.category and intent == "create":
                upd["category"] = d.category
        upd.update(intent=intent, intent_source=src, trace=[f"Intent = {intent} (engine: {src})"])
        log.info("route=%s engine=%s", intent, src)
        return upd

    def route(st):
        return {"knowledge": "knowledge", "lookup": "lookup", "create": "create", "confirm": "confirm",
                "decline": "cancel", "cancel": "cancel", "confirm_unclear": "confirm", "edit": "edit"}.get(st["intent"], "clarify")

    def safe_node(name, fn):
        def run(st):
            try:
                return fn(st)
            except Exception as error:
                # Do not claim a failed response proves a write never committed.
                log.error("node=%s unexpected_error=%s", name, type(error).__name__)
                return {"response": "That step failed unexpectedly. I can't confirm its outcome. "
                                    "Check the ticket list before retrying, or start a new conversation.",
                        "error": type(error).__name__, "tool_result": {"status": "tool_error"},
                        "awaiting_confirmation": False, "editing_ticket": False, "review_id": None,
                        "trace": st.get("trace", []) + [f"{name} -> tool_error"]}
        return run

    def knowledge(st):
        r = store.knowledge_search(st["user_input"])
        tr = st["trace"] + [f"Tool knowledge_search -> {r['status']}"]
        if r["status"] == "tool_error":
            return {"response": "I couldn't read the knowledge base right now, so I can't answer that reliably.",
                    "error": r["error"], "trace": tr}
        if r["status"] == "no_result":
            return {"response": "I couldn't find a documented answer for that in the knowledge base. "
                                "Try asking about VPN, Wi-Fi, laptops, email, printers, or software access — "
                                "or I can raise a support ticket.", "trace": tr}
        top, rest = r["hits"][0], r["hits"][1:]
        steps = "\n".join(f"{i}. {x}" for i, x in enumerate(top.steps, 1))
        msg = f"**{top.title}**\n\n{steps}"
        if rest:
            msg += "\n\nRelated: " + ", ".join(f"{h.article_id} {h.title}" for h in rest)
        return {"response": msg, "sources": [top.article_id] + [h.article_id for h in rest],
                "tool_result": {"status": "ok", "article": top.article_id}, "trace": tr}

    def lookup(st):
        m = TCK.search(st["user_input"])
        if not m:
            return {"response": "Which ticket would you like me to check? Please give its ID, e.g. TCK-1002.",
                    "trace": st["trace"] + ["No ticket ID found -> asked user"]}
        tid = m.group().upper()
        r = store.ticket_lookup(tid, st.get("employee_id"))
        tr = st["trace"] + [f"Tool ticket_lookup({tid}) -> {r['status']}"]
        if r["status"] == "found":
            return {"response": fmt_ticket(r["ticket"]), "ticket_id": tid, "last_ticket_id": tid,
                    "sources": ["ticket store"], "tool_result": {"status": "found"}, "trace": tr}
        if r["status"] == "not_found":
            return {"response": f"I couldn't find {tid} in the ticket records. Please check the ID and try again.",
                    "ticket_id": tid, "trace": tr}
        if r["status"] == "not_authorized":
            return {"response": f"{tid} belongs to a different employee than the one in this conversation, "
                                "so I can't show it.", "trace": tr}
        return {"response": "I couldn't reach the ticket database, so I can't confirm that ticket's status. "
                            "Nothing was changed.", "error": r["error"], "trace": tr}

    def create(st):
        text = st["user_input"]
        fresh = st.get("pending_action") != "create"
        edits = ticket_edits(text)
        issue: str | None = None if fresh else st.get("issue_description")
        emp = edits.get("employee_id", st.get("employee_id"))
        if isinstance(emp, str):
            emp = emp.strip().upper()
        cat = st.get("category")
        if "issue_description" in edits:
            issue = extract_issue(edits["issue_description"])
            inferred = guess_category(issue) if issue else None
            cat = inferred if inferred != "Other" or not fresh else cat or inferred
        if "category" in edits:
            cat = edits["category"].capitalize()
        if not issue:
            cat = None
        keep = {"pending_action": "create", "issue_description": issue, "category": cat, "employee_id": emp,
                "awaiting_confirmation": False, "editing_ticket": st.get("editing_ticket", False), "review_id": None}
        tr = st["trace"] + ["Creation flow: validating required details"]
        if cat and cat not in CATEGORIES:
            return {**keep, "category": None, "response": "Choose category Network, Hardware, Software, or Other.", "trace": tr}
        missing = []
        if not issue: missing.append("a short description of the issue")
        if not emp: missing.append("your employee ID (e.g. EMP1024)")
        if missing:
            return {**keep, "response": "To raise a ticket I still need " + " and ".join(missing) + ".", "trace": tr}
        assert issue is not None
        e = store.get_employee(emp)
        if e["status"] == "tool_error":
            return {**keep, "response": "I couldn't reach the employee records, so I haven't created anything.",
                    "error": e["error"], "trace": tr + ["Tool get_employee -> tool_error"]}
        if e["status"] == "not_found":
            return {**keep, "employee_id": None, "trace": tr + [f"Employee {emp} not found"],
                    "response": f"I don't recognise employee ID {emp}. Please re-enter it — I've kept your issue description."}
        try:
            req = CreateTicketRequest.model_validate({"employee_id": emp, "category": cat or guess_category(issue), "summary": issue})
        except ValidationError:
            return {**keep, "issue_description": None, "trace": tr + ["Validation failed"],
                    "response": "Please provide a valid employee ID, category, and an issue description of 8-500 characters."}
        d = store.find_active_duplicate(emp, req.summary)
        if d["status"] == "tool_error":
            return {**keep, "response": "I couldn't check for existing tickets, so I haven't created one.",
                    "error": d["error"], "trace": tr + ["Duplicate check -> tool_error"]}
        if d["status"] == "duplicate":
            t = d["ticket"]
            return {**CLEAR, "last_ticket_id": t.ticket_id, "sources": ["ticket store"],
                    "trace": tr + [f"Duplicate check -> existing {t.ticket_id}"],
                    "response": f"You already have an active request for this issue, so I haven't created a duplicate.\n\n{fmt_ticket(t)}"}
        name = e["employee"]["name"]
        return {**keep, "category": req.category, "issue_description": req.summary, "awaiting_confirmation": True,
                "editing_ticket": False, "review_id": uuid.uuid4().hex,
                "trace": tr + ["Employee valid; duplicate check passed; awaiting confirmation (nothing saved)"],
                "response": f"**Ready to create this ticket?**\n\n> {req.summary}\n\n{req.employee_id} · {name} · "
                            f"{req.category}\n\nNothing is saved until you confirm. Reply **yes** to create, **edit** to change details, or **no** to cancel."}

    def edit(st):
        return {"pending_action": "create", "editing_ticket": True, "awaiting_confirmation": False, "review_id": None,
                "response": "Tell me the corrected issue, employee ID, or category, or use the edit form. "
                            "I will show a fresh review before asking for confirmation. Nothing has been saved.",
                "trace": st["trace"] + ["Prior review invalidated; waiting for corrected details"]}

    def confirm(st):
        if st["intent"] == "confirm_unclear":
            return {"response": "Please reply **yes** to create, **edit** to change details, or **no** to cancel.",
                    "trace": st["trace"] + ["Waiting for a clear yes/no"]}
        if not st.get("awaiting_confirmation") or not YES.match(st["user_input"]):
            return {"response": "A fresh review and explicit confirmation are required. Nothing was saved."}
        try:
            req = CreateTicketRequest(employee_id=st["employee_id"], category=st["category"], summary=st["issue_description"])
        except ValidationError:
            return {**CLEAR, "response": "Something was missing, so I haven't created a ticket. Let's start again."}
        r = store.create_ticket(req)
        tr = st["trace"] + [f"Tool ticket_creation -> {r['status']}"]
        if r["status"] == "created":
            t = r["ticket"]
            return {**CLEAR, "last_ticket_id": t.ticket_id, "sources": ["ticket store"], "tool_result": {"status": "created"},
                    "trace": tr, "response": f"Done — your ticket **{t.ticket_id}** has been created with status OPEN."}
        if r["status"] == "duplicate":
            return {**CLEAR, "last_ticket_id": r["ticket"].ticket_id, "trace": tr,
                    "response": f"An active ticket already exists ({r['ticket'].ticket_id}); I haven't created another."}
        if r["status"] == "invalid_employee":
            return {"employee_id": None, "awaiting_confirmation": False, "review_id": None, "pending_action": "create",
                    "response": "That employee no longer exists. Please provide a valid employee ID; no ticket was created.", "trace": tr}
        return {"response": "I couldn't save the ticket (database error). No ticket was created. "
                            "Your details are kept — reply **yes** to retry.", "error": r["error"], "trace": tr}

    def cancel(st):
        return {**CLEAR, "response": "Cancelled. No ticket was created.", "trace": st["trace"] + ["No write performed"]}

    def clarify(st):
        return {"response": "I can look up an IT how-to, check a ticket's status (e.g. TCK-1002), or raise a support "
                            "ticket. What would you like to do?", "trace": st["trace"] + ["Intent unclear -> asked user"]}

    def respond(st):
        return {"messages": [{"role": "user", "content": st["user_input"]},
                             {"role": "assistant", "content": st["response"]}]}

    g = StateGraph(SupportState)
    for name, fn in [("intake", intake), ("knowledge", knowledge), ("lookup", lookup), ("create", create),
                     ("confirm", confirm), ("cancel", cancel), ("clarify", clarify), ("respond", respond)]:
        g.add_node(name, safe_node(name, fn))
    g.add_node("edit", safe_node("edit", edit))
    g.add_edge(START, "intake")
    g.add_conditional_edges("intake", route, ["knowledge", "lookup", "create", "confirm", "cancel", "clarify", "edit"])
    for n in ["knowledge", "lookup", "create", "confirm", "cancel", "clarify", "edit"]:
        g.add_edge(n, "respond")
    g.add_edge("respond", END)
    return g.compile(checkpointer=MemorySaver())


class Assistant:
    """Facade: one compiled graph; thread_id = one chat session. Tickets live in SQLite, not in graph state."""
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or Settings.from_env()
        self.store = Store(self.settings)
        self.store.ensure_ready()
        self.llm = LLMRouter(self.settings)
        self.graph = build_graph(self.settings, self.store, self.llm)

    @staticmethod
    def new_thread() -> str:
        return uuid.uuid4().hex

    def chat(self, thread_id: str, text: str) -> dict:
        return self.graph.invoke({"user_input": text}, {"configurable": {"thread_id": thread_id}})

    def state(self, thread_id: str) -> dict:
        return dict(self.graph.get_state({"configurable": {"thread_id": thread_id}}).values or {})

    def reset(self, thread_id: str) -> str:
        """Drop conversation memory only. Ticket rows are untouched."""
        try:
            self.graph.checkpointer.delete_thread(thread_id)
        except Exception:
            pass
        return self.new_thread()
