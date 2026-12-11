from app.services import KnowledgeBase, analytics, classify_ticket, parse_ticket_csv


def test_classification_detects_urgent_damage():
    result = classify_ticket("Urgent: my delivery arrived broken and may be unsafe")
    assert result["category"] == "delivery"
    assert result["priority"] == "high"
    assert result["sentiment"] == "negative"


def test_retrieval_returns_source():
    kb = KnowledgeBase()
    kb.add_document("policy.md", "Customers should report damaged delivery within seven days and attach photos.")
    results = kb.search("How do I report a damaged delivery?")
    assert results
    assert results[0]["source"] == "policy.md"


def test_csv_requires_schema():
    try:
        parse_ticket_csv(b"id,body\n1,hello\n")
    except ValueError as exc:
        assert "Missing required columns" in str(exc)
    else:
        raise AssertionError("Expected schema validation error")


def test_analytics_counts_open_tickets():
    frame = parse_ticket_csv(b"ticket_id,created_at,message,status\n1,2026-01-01,parcel late,open\n2,2026-01-02,thanks,closed\n")
    result = analytics(frame)
    assert result["total_tickets"] == 2
    assert result["open_tickets"] == 1
