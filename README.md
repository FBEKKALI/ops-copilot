# OpsCopilot — AI assistant for customer operations

A portfolio-ready, end-to-end GenAI application that turns support tickets and business documents into searchable knowledge, grounded answers, operational insights, and actionable ticket classifications.

> **Demo data only.** The repository contains synthetic records. Do not upload confidential customer data to a public demo.

## Dashboard preview

![OpsCopilot dashboard preview](<docs/images/Tableau de bord IA OpsCopilot.png>)

*Conceptual UI mockup for the portfolio. Metrics and example insights shown in the image are illustrative; the live dashboard displays values computed from the data loaded into the application.*

## Why a business would use it

Support and operations teams often have information split across CSV exports, procedures, and incident notes. OpsCopilot provides one workflow to:

- ingest CSV ticket exports and Markdown/TXT knowledge documents;
- retrieve relevant passages and answer questions with source references;
- classify tickets into categories and urgency levels;
- summarize recurring issues and expose basic KPIs;
- expose the workflow through a documented REST API.

## Architecture

```mermaid
flowchart LR
  A[CSV tickets + TXT/MD knowledge] --> B[Ingestion & validation]
  B --> C[Text normalization + chunking]
  C --> D[TF-IDF retrieval index]
  E[User question] --> F[FastAPI]
  F --> D
  D --> G[Grounded answer + sources]
  B --> H[Ticket analytics & classification]
  H --> I[KPIs]
  G --> J[REST API]
  I --> J
```

The default retrieval backend is intentionally lightweight and runs locally. The `LLM_PROVIDER` setting is reserved for connecting a company-approved LLM endpoint; the demo fallback does not invent an answer when evidence is missing. This makes the project runnable without API keys while keeping the integration boundary explicit.

## Quick start

### 1. Create an environment

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Run the API

```bash
uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000/docs> for interactive API documentation.

### 3. Launch the dashboard

In a second terminal:

```bash
streamlit run app/dashboard.py
```

Open <http://localhost:8501>. The dashboard includes KPIs, ticket classification, document Q&A with evidence, and upload controls.

Or start both services with Docker Compose:

```bash
docker compose up --build
```

Then open <http://localhost:8501> (dashboard) and <http://localhost:8000/docs> (API).

### 4. Try it

```bash
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/analytics/overview
curl -X POST http://127.0.0.1:8000/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"What should an agent do when a customer reports a damaged delivery?"}'
```

Load a new ticket CSV:

```bash
curl -X POST http://127.0.0.1:8000/ingest/tickets \
  -F 'file=@data/sample_tickets.csv'
```

Load a knowledge document:

```bash
curl -X POST http://127.0.0.1:8000/ingest/document \
  -F 'file=@data/returns_policy.md'
```

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Service health |
| GET | `/analytics/overview` | Ticket volume, categories, urgency, sentiment proxy |
| GET | `/tickets` | Browse normalized tickets |
| POST | `/ingest/tickets` | Import a CSV ticket export |
| POST | `/ingest/document` | Add a TXT/MD knowledge document |
| POST | `/ask` | Ask a question and receive grounded passages/sources |
| POST | `/tickets/classify` | Classify a ticket using transparent rules |

## Example response

`POST /ask` returns an answer, evidence snippets, source names, and a `grounded` flag. If the retrieval score is below the configured threshold, it explicitly says that the available knowledge base does not contain enough evidence.

## Quality and engineering choices

- **Typed API contracts:** Pydantic request/response models.
- **Input validation:** file extension and CSV schema checks; upload size limit.
- **Grounding:** answers are assembled only from retrieved evidence in demo mode.
- **Traceability:** every retrieved passage carries a document name and chunk identifier.
- **Tests:** unit and API tests for classification, retrieval, ingestion, and analytics.
- **Reproducibility:** pinned dependencies and Dockerfile.
- **Privacy by design:** local execution; synthetic sample data; no external API calls by default.

## Roadmap for a client deployment

1. Replace the demo TF-IDF index with a vector database selected for the client's scale and hosting constraints.
2. Add an approved LLM provider (Azure OpenAI, Azure AI Foundry, or a self-hosted model) behind a provider interface.
3. Add authentication, role-based access, audit logs, retention rules, and secrets management.
4. Add a human review queue and measure classification precision/recall on a client-labelled validation set.
5. Add retrieval evaluation (Recall@k, MRR), answer faithfulness review, latency and cost monitoring.
6. Deploy with CI/CD, observability, backups, and security review.

## Repository structure

```text
app/
  main.py          FastAPI routes
  schemas.py       Pydantic contracts
  services.py      Retrieval, ingestion, analytics, classification
  config.py        Settings
  seed.py          Demo data loader
  dashboard.py     Streamlit business dashboard
 data/             Synthetic demo dataset and policy
 tests/            Automated tests
 Dockerfile
 requirements.txt
```

## Important positioning for your portfolio

Describe this as a **production-oriented prototype**, not as a production system already deployed for a real client. In a client conversation, explain which components are demo-grade and what you would harden for their environment. Add a short screen recording showing ingestion → question with citations → analytics dashboard/API docs.

## License

MIT — see `LICENSE`.
