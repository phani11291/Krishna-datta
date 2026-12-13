from src.models import CreateTicketRequest
from src.tools import Store


def test_kb_vpn_password_top_hit(store):
    r = store.knowledge_search("How do I reset my VPN password?")
    assert r["status"] == "ok" and r["hits"][0].article_id == "KB-001"


def test_kb_no_result(store):
    assert store.knowledge_search("how do I order pizza")["status"] == "no_result"


def test_lookup_exact_status(store):
    assert store.ticket_lookup("TCK-1002")["ticket"].status == "IN_PROGRESS"


def test_lookup_not_found(store):
    assert store.ticket_lookup("TCK-9999")["status"] == "not_found"


def test_seed_is_idempotent(store):
    n = store.count(); store.seed(); assert store.count() == n


def test_create_assigns_unique_increasing_ids(store):
    a = store.create_ticket(CreateTicketRequest(employee_id="EMP1025", category="Network", summary="Wi-Fi keeps dropping"))
    b = store.create_ticket(CreateTicketRequest(employee_id="EMP1026", category="Software", summary="Need Visio licence"))
    assert a["ticket"].ticket_id == "TCK-1005" and b["ticket"].ticket_id == "TCK-1006"


def test_duplicate_blocked_in_tool(store):
    r = store.create_ticket(CreateTicketRequest(employee_id="EMP1024", category="Network", summary="VPN is broken again"))
    assert r["status"] == "duplicate" and r["ticket"].ticket_id == "TCK-1002"


def test_resolved_ticket_is_not_a_duplicate(store):
    r = store.create_ticket(CreateTicketRequest(employee_id="EMP1025", category="Hardware", summary="Printer offline again"))
    assert r["status"] == "created"


def test_db_failure_reports_tool_error(settings):
    settings.database_path = "/nonexistent_dir/x.db"
    s = Store(settings)
    assert s.ticket_lookup("TCK-1002")["status"] == "tool_error"
    r = s.create_ticket(CreateTicketRequest(employee_id="EMP1025", category="Other", summary="Something broke"))
    assert r["status"] == "tool_error"
