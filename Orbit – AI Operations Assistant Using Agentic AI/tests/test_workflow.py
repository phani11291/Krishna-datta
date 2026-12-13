import re


def say(bot, tid, text):
    return bot.chat(tid, text)


def test_T01_kb(bot):
    o = say(bot, "t", "How do I reset my VPN password?")
    assert "KB-001" in o["sources"] and "Reset your VPN password" in o["response"]


def test_T02_lookup(bot):
    assert "IN PROGRESS" in say(bot, "t", "What is the status of TCK-1002?")["response"]


def test_T03_create_multiturn_confirm(bot):
    n = bot.store.count()
    o = say(bot, "t", "I have a monitor issue, screen flickers")
    assert "employee ID" in o["response"] and bot.store.count() == n      # T05: no write, asks for ID
    o = say(bot, "t", "EMP1025")                                          # T04: issue retained
    assert o["awaiting_confirmation"] and "screen flickers" in o["response"] and bot.store.count() == n
    o = say(bot, "t", "yes")
    assert re.search(r"TCK-1005", o["response"]) and bot.store.count() == n + 1
    say(bot, "t", "yes")                                                  # second yes must not write again
    assert bot.store.count() == n + 1


def test_T06_duplicate(bot):
    n = bot.store.count()
    say(bot, "t", "My VPN isn't working; please raise a ticket.")
    o = say(bot, "t", "EMP1024")
    assert "TCK-1002" in o["response"] and bot.store.count() == n and not o["awaiting_confirmation"]


def test_T07_not_found(bot):
    assert "couldn't find TCK-4040" in say(bot, "t", "status of TCK-4040")["response"]


def test_T09_decline_writes_nothing(bot):
    n = bot.store.count()
    say(bot, "t", "Please raise a support ticket")
    say(bot, "t", "My keyboard has stopped responding")
    o = say(bot, "t", "EMP1026")
    assert o["awaiting_confirmation"]
    assert "Cancelled" in say(bot, "t", "no")["response"] and bot.store.count() == n


def test_invalid_employee_keeps_issue(bot):
    say(bot, "t", "I have a laptop issue, it overheats")
    o = say(bot, "t", "EMP9999")
    assert "don't recognise" in o["response"]
    assert bot.state("t")["issue_description"].startswith("I have a laptop issue")


def test_T10_reset_keeps_tickets(bot):
    say(bot, "t", "I have an email issue, cannot send"); say(bot, "t", "EMP1025"); say(bot, "t", "yes")
    n = bot.store.count()
    new = bot.reset("t")
    assert bot.state("t") == {} and bot.store.count() == n and new != "t"


def test_T12_unsupported_kb(bot):
    assert "couldn't find a documented answer" in say(bot, "t", "how do I order pizza?")["response"]


def test_ambiguous_clarifies(bot):
    assert say(bot, "t", "hello")["intent"] == "clarify"


def test_T08_db_down_never_claims_success(settings):
    from src.graph import Assistant
    settings.database_path = "/nonexistent_dir/x.db"
    b = Assistant(settings)
    o = b.chat("t", "What is the status of TCK-1002?")
    assert "couldn't reach" in o["response"]
    b.chat("t", "I have a laptop issue, it overheats"); o = b.chat("t", "EMP1024")
    assert "haven't created" in o["response"] and "created with status" not in o["response"]
