from pathlib import Path

import pandas as pd
from fastapi import FastAPI, File, HTTPException, UploadFile

from app.config import ALLOWED_DOCUMENT_EXTENSIONS, ALLOWED_TICKET_EXTENSIONS, MAX_UPLOAD_BYTES
from app.schemas import AskRequest, AskResponse, ClassifyRequest, TicketClassification
from app.seed import load_demo
from app.services import KnowledgeBase, analytics, classify_ticket, parse_ticket_csv

app = FastAPI(title="OpsCopilot API", version="1.0.0", description="Grounded knowledge assistant and customer operations analytics.")
kb = KnowledgeBase()
tickets = load_demo(kb)


@app.get("/health")
def health():
    return {"status": "ok", "knowledge_chunks": len(kb.chunks), "tickets_loaded": len(tickets)}


@app.get("/analytics/overview")
def get_analytics():
    return analytics(tickets)


@app.get("/tickets")
def get_tickets(limit: int = 100):
    if limit < 1 or limit > 500:
        raise HTTPException(status_code=400, detail="limit must be between 1 and 500")
    return tickets.head(limit).to_dict(orient="records")


@app.post("/ask", response_model=AskResponse)
def ask(payload: AskRequest):
    evidence = kb.search(payload.question, payload.top_k)
    if not evidence or evidence[0]["score"] < 0.04:
        return {"answer": "I don't have enough evidence in the current knowledge base to answer reliably. Please add the relevant procedure or document.", "grounded": False, "evidence": []}
    excerpts = "\n".join(f"- {item['excerpt']} (source: {item['source']})" for item in evidence)
    return {"answer": "Relevant information found in the knowledge base:\n" + excerpts, "grounded": True, "evidence": evidence}


@app.post("/tickets/classify", response_model=TicketClassification)
def classify(payload: ClassifyRequest):
    return classify_ticket(payload.text)


async def read_upload(file: UploadFile, allowed: set[str]) -> bytes:
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in allowed:
        raise HTTPException(status_code=415, detail=f"Allowed file types: {', '.join(sorted(allowed))}")
    raw = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds 5 MB limit")
    if not raw:
        raise HTTPException(status_code=400, detail="Empty file")
    return raw


@app.post("/ingest/document")
async def ingest_document(file: UploadFile = File(...)):
    raw = await read_upload(file, ALLOWED_DOCUMENT_EXTENSIONS)
    try:
        content = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="Document must be UTF-8 encoded")
    count = kb.add_document(Path(file.filename or "document.txt").name, content)
    return {"source": Path(file.filename or "document.txt").name, "chunks_added": count, "knowledge_chunks": len(kb.chunks)}


@app.post("/ingest/tickets")
async def ingest_tickets(file: UploadFile = File(...)):
    global tickets
    raw = await read_upload(file, ALLOWED_TICKET_EXTENSIONS)
    try:
        incoming = parse_ticket_csv(raw)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    tickets = pd.concat([tickets, incoming], ignore_index=True)
    return {"tickets_added": int(len(incoming)), "total_tickets": int(len(tickets))}
