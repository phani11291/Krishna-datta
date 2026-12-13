"""Deterministic tools: knowledge search + SQLite ticket operations.
All results are plain dicts with a 'status' key so callers never guess."""
import json
import logging
import re
import sqlite3
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from .config import Settings
from pydantic import TypeAdapter

from .models import CreateTicketRequest, KnowledgeArticle, KnowledgeHit, Ticket

log = logging.getLogger("orbit.tools")
ACTIVE = ("OPEN", "IN_PROGRESS")
STOP = set("a an the i my me to do how what is of for in on and or can you please need want it with this that are be get".split())
TOPICS = {
    "vpn": r"\bvpn\b", "wifi": r"wi-?fi|wireless|internet", "laptop": r"laptop|computer|notebook",
    "email": r"e-?mail|outlook|mailbox", "printer": r"print", "software": r"software|licen[cs]e|install",
    "monitor": r"monitor|display|screen", "keyboard": r"keyboard", "mouse": r"\bmouse\b",
}
PROBLEMS = {
    "theft": r"stolen|theft|missing|\blost\b",
    "performance": r"slow|freez|performance|lag|sluggish",
    "heat": r"overheat|too hot|heating",
    "damage": r"crack|shatter|spill|physical damage",
    "authentication": r"password|login|log in|sign.?in|credential|mfa|authenticator|locked|unlock",
    "connectivity": r"drop|disconnect|intermittent|unstable|offline|cannot connect|can't connect|won't connect",
    "power": r"battery|charg|power|turn on|boot",
    "paper_jam": r"paper jam|jammed",
    "flicker": r"flicker|blink",
    "licence": r"licen[cs]e|permission|access denied",
    "generic_failure": r"broken|not working|isn't working|stopped responding",
}


def same_issue(left: str, right: str) -> bool:
    """Conservative heuristic, not semantic matching. Shared device alone is insufficient."""
    norm = lambda text: re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()
    if norm(left) == norm(right):
        return True
    # Explicit asset IDs / floor numbers identify different devices or locations.
    for pattern in (r"\b(?:asset|device)(?:\s+id)?\s*[:#-]?\s*([a-z]*\d[a-z0-9-]*)\b", r"\bfloor\s+(\d+)\b"):
        a, b = set(re.findall(pattern, left.lower())), set(re.findall(pattern, right.lower()))
        if a and b and a.isdisjoint(b):
            return False
    a_topics, b_topics = topics(left), topics(right)
    a_problems = {k for k, rx in PROBLEMS.items() if re.search(rx, left.lower())}
    b_problems = {k for k, rx in PROBLEMS.items() if re.search(rx, right.lower())}
    a_specific, b_specific = a_problems - {"generic_failure"}, b_problems - {"generic_failure"}
    if a_topics and b_topics and a_topics.isdisjoint(b_topics):
        return False
    if a_specific and b_specific and a_specific.isdisjoint(b_specific):
        return False
    if a_topics & b_topics:
        if a_specific & b_specific:
            return True
        # Keep the demo's vague VPN/network-failure duplicate behavior, but do not
        # equate password, theft, damage, or other specific issues with connectivity.
        if (a_topics & b_topics) & {"vpn", "wifi"}:
            if (("generic_failure" in a_problems and not a_specific and b_specific == {"connectivity"}) or
                    ("generic_failure" in b_problems and not b_specific and a_specific == {"connectivity"})):
                return True
    boilerplate = {"raise", "create", "ticket", "support", "request", "issue", "problem", "again"}
    a, b = _tokens(left) - boilerplate, _tokens(right) - boilerplate
    return len(a & b) >= 3 and len(a & b) / max(1, len(a | b)) >= .75


def topics(text: str) -> set:
    return {k for k, rx in TOPICS.items() if re.search(rx, text.lower())}


def _tokens(text: str) -> set:
    out = set()
    for w in re.findall(r"[a-z0-9]+", text.lower().replace("wi-fi", "wifi")):
        if w not in STOP:
            out.add(w[:-1] if len(w) > 3 and w.endswith("s") else w)
    return out


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    def __init__(self, s: Settings):
        self.s = s

    # ---------- infrastructure ----------
    @contextmanager
    def _conn(self):
        c = sqlite3.connect(self.s.database_path, timeout=5, isolation_level=None)
        c.row_factory = sqlite3.Row
        try:
            yield c
        finally:
            try:
                if c.in_transaction:
                    c.rollback()
            finally:
                c.close()

    def init_db(self) -> None:
        with self._conn() as c:
            c.execute("""CREATE TABLE IF NOT EXISTS employees(
                employee_id TEXT PRIMARY KEY, name TEXT NOT NULL, department TEXT NOT NULL)""")
            c.execute("""CREATE TABLE IF NOT EXISTS tickets(
                ticket_id TEXT PRIMARY KEY, employee_id TEXT NOT NULL, category TEXT NOT NULL,
                summary TEXT NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL)""")
            c.execute("CREATE INDEX IF NOT EXISTS idx_tickets_employee ON tickets(employee_id)")

    def seed(self) -> dict:
        """Idempotent: INSERT OR IGNORE on stable IDs."""
        self.init_db()
        emps = json.loads(Path(self.s.employees_path).read_text(encoding="utf-8"))
        tks = json.loads(Path(self.s.tickets_path).read_text(encoding="utf-8"))
        created = {"employees": 0, "tickets": 0}
        with self._conn() as c:
            for e in emps:
                created["employees"] += c.execute("INSERT OR IGNORE INTO employees VALUES(?,?,?)",
                                                  (e["employee_id"], e["name"], e["department"])).rowcount
            now = _now()
            for t in tks:
                created["tickets"] += c.execute("INSERT OR IGNORE INTO tickets VALUES(?,?,?,?,?,?,?)",
                    (t["ticket_id"], t["employee_id"], t["category"], t["summary"], t["status"], now, now)).rowcount
        return created

    def ensure_ready(self) -> None:
        if not Path(self.s.database_path).exists():
            try:
                self.seed()
            except (sqlite3.Error, OSError, ValueError, TypeError, KeyError) as e:
                log.error("DB bootstrap failed: %s", e)

    # ---------- Tool 1: knowledge search ----------
    def knowledge_search(self, query: str, limit: int = 3) -> dict:
        t0 = time.time()
        if not query.strip():
            return {"status": "no_result", "hits": []}
        try:
            arts = TypeAdapter(list[KnowledgeArticle]).validate_json(
                Path(self.s.knowledge_path).read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            return {"status": "tool_error", "error": str(e)}
        q = _tokens(query)
        hits = []
        for a in arts:
            kw = set().union(*[_tokens(k) for k in a.keywords])
            score = 3 * len(q & kw) + 2 * len(q & _tokens(a.title)) + len(q & _tokens(a.content))
            if score >= 3:
                hits.append(KnowledgeHit(article_id=a.article_id, title=a.title, topic=a.topic,
                                         content=a.content, steps=a.steps, score=score))
        hits.sort(key=lambda h: -h.score)
        log.info("tool=knowledge_search hits=%d ms=%d", len(hits), (time.time() - t0) * 1000)
        return {"status": "ok" if hits else "no_result", "hits": hits[:limit]}

    # ---------- Tool 2: ticket lookup ----------
    def ticket_lookup(self, ticket_id: str, employee_id: str | None = None) -> dict:
        try:
            with self._conn() as c:
                row = c.execute("SELECT * FROM tickets WHERE ticket_id=?", (ticket_id.upper(),)).fetchone()
            t = Ticket(**dict(row)) if row else None
        except (sqlite3.Error, ValueError, TypeError) as e:
            log.error("tool=ticket_lookup error=%s", e)
            return {"status": "tool_error", "error": str(e)}
        if not row:
            return {"status": "not_found"}
        assert t is not None
        if employee_id and t.employee_id != employee_id:
            return {"status": "not_authorized", "ticket_id": t.ticket_id}
        return {"status": "found", "ticket": t}

    # ---------- employees ----------
    def get_employee(self, employee_id: str) -> dict:
        try:
            with self._conn() as c:
                row = c.execute("SELECT * FROM employees WHERE employee_id=?", (employee_id,)).fetchone()
        except sqlite3.Error as e:
            return {"status": "tool_error", "error": str(e)}
        return {"status": "found", "employee": dict(row)} if row else {"status": "not_found"}

    def list_tickets(self) -> dict:
        try:
            with self._conn() as c:
                rows = [Ticket(**dict(r)).model_dump() for r in c.execute("SELECT * FROM tickets ORDER BY ticket_id")]
            return {"status": "ok", "tickets": rows}
        except (sqlite3.Error, ValueError, TypeError) as e:
            log.error("tool=list_tickets error=%s", type(e).__name__)
            return {"status": "tool_error", "error": str(e), "tickets": []}

    def count(self) -> int:
        with self._conn() as c:
            return c.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]

    # ---------- Tool 3: ticket creation ----------
    @staticmethod
    def _dup(c, employee_id: str, summary: str):
        rows = c.execute("SELECT * FROM tickets WHERE employee_id=? AND status IN ('OPEN','IN_PROGRESS')",
                         (employee_id,)).fetchall()
        for r in rows:
            if same_issue(r["summary"], summary):
                return Ticket(**dict(r))
        return None

    def find_active_duplicate(self, employee_id: str, summary: str) -> dict:
        try:
            with self._conn() as c:
                t = self._dup(c, employee_id, summary)
        except (sqlite3.Error, ValueError, TypeError) as e:
            return {"status": "tool_error", "error": str(e)}
        return {"status": "duplicate", "ticket": t} if t else {"status": "none"}

    def create_ticket(self, req: CreateTicketRequest) -> dict:
        """Single transaction: re-check duplicate, generate ID, insert. Caller must hold user confirmation."""
        try:
            req = CreateTicketRequest.model_validate(req.model_dump())
            with self._conn() as c:
                c.execute("BEGIN IMMEDIATE")
                if not c.execute("SELECT 1 FROM employees WHERE employee_id=?", (req.employee_id,)).fetchone():
                    return {"status": "invalid_employee"}
                dup = self._dup(c, req.employee_id, req.summary)
                if dup:
                    c.execute("ROLLBACK")
                    return {"status": "duplicate", "ticket": dup}
                n = c.execute("SELECT COALESCE(MAX(CAST(SUBSTR(ticket_id,5) AS INTEGER)),1000) FROM tickets").fetchone()[0]
                tid, now = f"TCK-{n + 1}", _now()
                c.execute("INSERT INTO tickets VALUES(?,?,?,?,?,?,?)",
                          (tid, req.employee_id, req.category, req.summary, "OPEN", now, now))
                c.execute("COMMIT")
                log.info("tool=ticket_creation ok id=%s", tid)
                return {"status": "created", "ticket": Ticket(ticket_id=tid, employee_id=req.employee_id,
                        category=req.category, summary=req.summary, status="OPEN", created_at=now, updated_at=now)}
        except (sqlite3.Error, ValueError, TypeError) as e:
            log.error("tool=ticket_creation error=%s", e)
            return {"status": "tool_error", "error": str(e)}
