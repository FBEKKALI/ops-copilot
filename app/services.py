from __future__ import annotations

import io
import re
from dataclasses import dataclass
from typing import Iterable

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

REQUIRED_TICKET_COLUMNS = {"ticket_id", "created_at", "message", "status"}


@dataclass
class Chunk:
    source: str
    chunk_id: int
    text: str


class KnowledgeBase:
    def __init__(self) -> None:
        self.chunks: list[Chunk] = []
        self.vectorizer: TfidfVectorizer | None = None
        self.matrix = None

    @staticmethod
    def split(text: str, max_words: int = 110, overlap: int = 20) -> list[str]:
        words = re.sub(r"\s+", " ", text).strip().split()
        if not words:
            return []
        result = []
        start = 0
        while start < len(words):
            end = min(start + max_words, len(words))
            result.append(" ".join(words[start:end]))
            if end == len(words):
                break
            start = end - overlap
        return result

    def add_document(self, source: str, text: str) -> int:
        pieces = self.split(text)
        for index, piece in enumerate(pieces):
            self.chunks.append(Chunk(source=source, chunk_id=index, text=piece))
        self._fit()
        return len(pieces)

    def _fit(self) -> None:
        if not self.chunks:
            self.vectorizer, self.matrix = None, None
            return
        self.vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        self.matrix = self.vectorizer.fit_transform([c.text for c in self.chunks])

    def search(self, question: str, top_k: int = 3) -> list[dict]:
        if not self.chunks or self.vectorizer is None or self.matrix is None:
            return []
        query = self.vectorizer.transform([question])
        scores = cosine_similarity(query, self.matrix).ravel()
        ranked = scores.argsort()[::-1][:top_k]
        return [
            {"source": self.chunks[i].source, "chunk_id": self.chunks[i].chunk_id,
             "score": round(float(scores[i]), 4), "excerpt": self.chunks[i].text}
            for i in ranked if scores[i] > 0
        ]


def classify_ticket(text: str) -> dict:
    value = text.lower()
    rules = {
        "delivery": ["delivery", "delivered", "shipment", "courier", "package", "parcel"],
        "refund": ["refund", "reimbursement", "money back", "charged twice"],
        "product_quality": ["broken", "damaged", "defect", "not working", "quality"],
        "account": ["login", "password", "account", "sign in"],
        "other": [],
    }
    scores = {category: sum(term in value for term in terms) for category, terms in rules.items()}
    category = max(scores, key=scores.get)
    if scores[category] == 0:
        category = "other"
    urgent_terms = ["urgent", "asap", "fraud", "safety", "injury", "chargeback"]
    priority = "high" if any(term in value for term in urgent_terms) else "normal"
    negative = ["angry", "disappointed", "terrible", "broken", "unacceptable", "frustrated"]
    positive = ["thank you", "great", "happy", "excellent", "appreciate"]
    sentiment = "negative" if any(t in value for t in negative) else "positive" if any(t in value for t in positive) else "neutral"
    rationale = [f"Category selected from matching terms: {', '.join(t for t in rules[category] if t in value) or 'no category keyword matched'}."]
    rationale.append("High priority keyword detected." if priority == "high" else "No high-priority keyword detected.")
    return {"category": category, "priority": priority, "sentiment": sentiment, "rationale": rationale}


def parse_ticket_csv(raw: bytes) -> pd.DataFrame:
    try:
        frame = pd.read_csv(io.BytesIO(raw))
    except Exception as exc:
        raise ValueError(f"Unable to parse CSV: {exc}") from exc
    missing = REQUIRED_TICKET_COLUMNS - set(frame.columns)
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")
    frame = frame.fillna("")
    if "category" not in frame.columns:
        frame["category"] = frame["message"].apply(lambda x: classify_ticket(str(x))["category"])
    if "priority" not in frame.columns:
        frame["priority"] = frame["message"].apply(lambda x: classify_ticket(str(x))["priority"])
    if "sentiment" not in frame.columns:
        frame["sentiment"] = frame["message"].apply(lambda x: classify_ticket(str(x))["sentiment"])
    return frame


def analytics(frame: pd.DataFrame) -> dict:
    if frame.empty:
        return {"total_tickets": 0, "open_tickets": 0, "by_category": {}, "by_priority": {}, "by_sentiment": {}}
    return {
        "total_tickets": int(len(frame)),
        "open_tickets": int(frame["status"].astype(str).str.lower().isin(["open", "pending", "in progress"]).sum()),
        "by_category": {str(k): int(v) for k, v in frame["category"].value_counts().to_dict().items()},
        "by_priority": {str(k): int(v) for k, v in frame["priority"].value_counts().to_dict().items()},
        "by_sentiment": {str(k): int(v) for k, v in frame["sentiment"].value_counts().to_dict().items()},
    }
