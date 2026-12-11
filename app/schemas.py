from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(min_length=5, max_length=1000)
    top_k: int = Field(default=3, ge=1, le=8)


class Evidence(BaseModel):
    source: str
    chunk_id: int
    score: float
    excerpt: str


class AskResponse(BaseModel):
    answer: str
    grounded: bool
    evidence: list[Evidence]


class ClassifyRequest(BaseModel):
    text: str = Field(min_length=3, max_length=5000)


class TicketClassification(BaseModel):
    category: str
    priority: str
    sentiment: str
    rationale: list[str]
