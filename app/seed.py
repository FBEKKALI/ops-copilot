from app.config import DATA_DIR
from app.services import KnowledgeBase, parse_ticket_csv


def load_demo(kb: KnowledgeBase):
    policy = DATA_DIR / "returns_policy.md"
    kb.add_document(policy.name, policy.read_text(encoding="utf-8"))
    tickets = parse_ticket_csv((DATA_DIR / "sample_tickets.csv").read_bytes())
    return tickets
