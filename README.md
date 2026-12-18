# SmartNews AI Service

**From scattered headlines to one clear story.**

SmartNews AI Service is the Python-based intelligence layer of **SmartNews**, a multi-source news platform built with a Spring Boot backend and a React frontend. It turns publisher-provided article data into structured, source-grounded insights that editors can review before publication.

This README describes the **intended fully implemented version** of the AI service. It is a target-state project document; features and endpoints should be aligned with the implementation before the README is published as a description of a working release.

## Overview

News coverage is often distributed across multiple publishers. SmartNews helps readers follow an event through a single **Story** without confusing a publisher's original article with SmartNews's own editorial work.

The AI service supports the pipeline:

```text
Publisher article URLs / RSS / existing dataset
                  |
                  v
     SmartNews Spring Boot backend
       - source and URL validation
       - controlled HTML fetching
       - article storage and review
                  |
                  | internal authenticated HTTP/JSON
                  v
          SmartNews AI Service
       - Trafilatura text extraction
       - multilingual embeddings
       - related-article clustering
       - story summarization
       - cross-source comparison
       - grounded story Q&A
                  |
                  v
         Structured AI results
                  |
                  v
      Spring Boot persists results
                  |
                  v
         Staff / Admin review
                  |
                  v
     Published Story in React UI
```

**Division of responsibility:** Spring Boot owns authentication, source management, editorial workflows, database persistence, and public APIs. Python handles extraction and AI inference. The Python extraction endpoint processes HTML supplied by Spring Boot; it **does not fetch arbitrary URLs**.

## Key Features

| Module | Purpose |
| --- | --- |
| **Article content extraction** | Use Trafilatura to extract readable article text from HTML while filtering navigation, comments, and much of the page boilerplate. |
| **Multilingual semantic embeddings** | Represent Vietnamese and multilingual news content as vectors for semantic matching. |
| **Story clustering** | Suggest groups of articles covering the same event, using semantic similarity together with publication time and source information. |
| **Story candidates** | Return suggested article groups for Staff/Admin to inspect, edit, accept, or ignore. |
| **AI summaries** | Generate a concise story-level summary from the available, authorized source material. |
| **Cross-source comparison** | Identify supported common points, differing claims, and unresolved information. |
| **Source-grounded answers** | Answer questions about a Story using supplied evidence, with article references. |
| **Structured responses** | Return JSON objects that the Java backend can validate and persist. |
| **Internal API protection** | Require a shared internal API key; keep the service private to trusted backend callers. |

AI output is **assistance for editors, not an automated truth verdict**. A similarity score does not prove that two articles cover the exact same event; an LLM response does not establish that a claim is true. SmartNews requires editorial review before AI-generated analysis is published.

## Technology Stack

- **Python 3.11+** — application runtime.
- **FastAPI** — REST endpoints and request/response validation.
- **Pydantic** — typed JSON contracts.
- **Uvicorn** — ASGI application server.
- **Trafilatura** — article-body extraction from HTML.
- **Sentence Transformers / Hugging Face models** — multilingual text embeddings.
- **NumPy / scikit-learn** — similarity processing and clustering utilities.
- **Configurable LLM provider** — story summarization, comparison, and question answering.
- **Spring Boot (Java)** — upstream caller and owner of the SmartNews database and editorial workflow.

Model selection, score thresholds, and LLM settings should be validated against a Vietnamese news evaluation set; they are configuration choices rather than guaranteed accuracy figures.

## Repository Structure

```text
smartnews-ai-service/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI application entry point
│   ├── core/
│   │   ├── config.py          # Environment-based configuration
│   │   └── security.py        # Internal API authentication
│   ├── api/
│   │   ├── extraction.py      # HTML -> clean article content
│   │   ├── clustering.py      # Related-article suggestions
│   │   └── stories.py         # Analysis and grounded Q&A
│   ├── schemas/
│   │   ├── article.py         # Extraction and article payloads
│   │   ├── clustering.py      # Cluster request/response contracts
│   │   └── story.py          # Analysis and Q&A contracts
│   └── services/
│       ├── extractor.py       # Trafilatura wrapper
│       ├── embeddings.py      # Vector generation
│       ├── clustering.py      # Candidate grouping
│       ├── analysis.py        # Evidence-based synthesis
│       └── qa.py              # Story question answering
├── tests/
│   ├── test_extraction.py
│   ├── test_clustering.py
│   └── test_story_analysis.py
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

> The tree above represents the modular **target architecture**. An early-stage implementation can begin with `app/main.py` and split into these modules as features are added.

## Getting Started

### Prerequisites

- Python installed and available on `PATH` (Windows: `py`; Linux/macOS: `python3`).
- The SmartNews Spring Boot backend for end-to-end integration.
- Access to any embedding model weights and LLM provider configured for your deployment.

### 1. Clone the repository

```bash
git clone https://github.com/dangvinhxuanhai/smartnews-ai-service.git
cd smartnews-ai-service
```

### 2. Create a virtual environment

**Windows PowerShell**

```powershell
py -3 -m venv venv
.\venv\Scripts\Activate.ps1
```

**Linux / macOS**

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Configure the environment

Create `.env` from `.env.example`, or set the environment variables through the IDE or process manager.

```dotenv
# Required for all protected internal endpoints.
SMARTNEWS_AI_KEY=replace-with-a-long-random-secret

# Recommended for local development: bind to loopback only.
AI_HOST=127.0.0.1
AI_PORT=8001

# Example model/configuration choices for the target implementation.
EMBEDDING_MODEL=intfloat/multilingual-e5-small
CLUSTER_SIMILARITY_THRESHOLD=0.82
LLM_PROVIDER=your-configured-provider
LLM_MODEL=your-configured-model
LLM_API_KEY=replace-if-your-provider-requires-one
```

`CLUSTER_SIMILARITY_THRESHOLD=0.82` is only a **configuration example**, not a validated threshold. Tune it on labeled, real-world Vietnamese news pairs. Never commit `.env`, API keys, private article datasets, or downloaded model credentials.

For the initial extraction-only stage, `SMARTNEWS_AI_KEY` is sufficient.

### 5. Start the service

**PowerShell**

```powershell
$env:SMARTNEWS_AI_KEY="replace-with-a-long-random-secret"
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

**Linux / macOS**

```bash
export SMARTNEWS_AI_KEY="replace-with-a-long-random-secret"
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

Local development endpoints:

- Health: `GET http://127.0.0.1:8001/health`
- API documentation: `http://127.0.0.1:8001/docs`

`--reload` is for development only. Production deployment should use a supervised process with suitable worker and resource settings.

## API Reference

The examples below illustrate the **target HTTP contracts**. The extraction endpoint is implemented first; the remaining endpoints are added as their modules are developed. They should not be treated as confirmed live routes until the corresponding code is deployed.

All processing endpoints expect:

```http
X-Internal-API-Key: <SMARTNEWS_AI_KEY>
Content-Type: application/json
```

### `GET /health`

Checks application availability. Returns a simple status without exposing secrets or model configuration.

```json
{
  "status": "ok"
}
```

### `POST /v1/extract`

Extracts the main text from **HTML already fetched by Spring Boot**. The `url` is context for parsing; Python does not request that URL.

**Request**

```json
{
  "url": "https://example.com/news/example-article",
  "html": "<html><body><article><h1>Headline</h1><p>Full example article text...</p></article></body></html>"
}
```

**Response** (illustrative)

```json
{
  "content": "Full example article text...",
  "characterCount": 1124,
  "status": "SUCCESS"
}
```

Extraction responses can indicate `SUCCESS` or `INSUFFICIENT`. HTTP errors represent invalid requests, authentication failures, or processing failures. The Java backend also tracks `PARTIAL`, `FAILED`, and `NOT_ATTEMPTED` for its broader import workflow.

### `POST /v1/clustering/suggest`

Suggests groups of related articles based on their metadata and available text. The caller retains ownership of article IDs.

**Request**

```json
{
  "articles": [
    {
      "externalArticleId": 302,
      "sourceId": 1,
      "title": "Vietnam announces new energy cooperation plan",
      "summary": "Coverage of a cross-border electricity initiative.",
      "publishedAt": "2026-01-10T08:00:00"
    },
    {
      "externalArticleId": 845,
      "sourceId": 2,
      "title": "New electricity partnership discussed",
      "summary": "Another publisher reports on the initiative.",
      "publishedAt": "2026-01-10T10:00:00"
    }
  ]
}
```

**Response** (illustrative)

```json
{
  "candidates": [
    {
      "articleIds": [302, 845],
      "suggestedTitle": "Energy cooperation initiative",
      "similarityScore": 0.89,
      "modelVersion": "configured-embedding-model"
    }
  ]
}
```

Scores express model similarity, **not factual accuracy or publishing confidence**. Java stores candidate records and waits for editorial confirmation.

### `POST /v1/stories/analyze`

Receives a selected Story and its authorized, reviewed source material. Returns a draft analysis that can be reviewed before publication.

**Request** (illustrative)

```json
{
  "storyId": 15,
  "articles": [
    {
      "externalArticleId": 302,
      "sourceName": "Publisher A",
      "title": "Example headline",
      "content": "Authorized source text for analysis..."
    },
    {
      "externalArticleId": 845,
      "sourceName": "Publisher B",
      "title": "Another headline",
      "content": "Additional authorized source text..."
    }
  ]
}
```

**Response** (illustrative)

```json
{
  "storyId": 15,
  "summary": "Draft multi-source summary requiring editorial review.",
  "keyFacts": [
    {
      "text": "Example fact supported by the supplied sources.",
      "sourceArticleIds": [302, 845]
    }
  ],
  "agreements": [],
  "differences": [],
  "unverifiedClaims": [],
  "requiresReview": true
}
```

Every substantive comparison or key fact should carry evidence references to actual source article IDs. If the input lacks evidence, the service should acknowledge uncertainty or insufficient data rather than invent details.

### `POST /v1/stories/ask`

Answers a question about a Story **only from the provided, authorized Story context**. Returns supporting article references and an explicit inability to answer when evidence is insufficient.

**Request** (illustrative)

```json
{
  "storyId": 15,
  "question": "What do the sources agree on?",
  "articles": [
    {
      "externalArticleId": 302,
      "content": "Authorized source excerpt..."
    }
  ]
}
```

**Response** (illustrative)

```json
{
  "answer": "The available evidence is insufficient to establish agreement among sources.",
  "sourceArticleIds": [],
  "insufficientEvidence": true
}
```

## Integration with SmartNews Backend

The services use a private, authenticated HTTP/JSON connection:

```text
POST /api/external-articles/import     (Java public-facing CMS API)
  -> SafeNewsPageFetcher               (validate and fetch HTML)
  -> POST /v1/extract                  (Python extraction)
  -> ExternalArticle.Content           (Java writes when permitted)
  -> ExtractionStatus                  (SUCCESS / PARTIAL / ...)
  -> ReviewStatus = Pending            (editorial review remains separate)
```

Spring Boot configuration:

```properties
ai.service.base-url=${AI_SERVICE_URL:http://127.0.0.1:8001}
ai.service.api-key=${SMARTNEWS_AI_KEY}
```

Java must not treat `SUCCESS` from the extractor as permission to publish or reuse a source article. `ExtractionStatus` is a technical outcome; `ReviewStatus` is an editorial decision.

For clustering and story analysis, Spring Boot sends reviewed article data, validates returned IDs and source references, persists the results, and exposes them to the CMS for Staff/Admin review. The Python service should not need direct write access to SmartNews SQL Server.

## Safety, Source Rights, and Editorial Rules

1. **No arbitrary URL fetching in Python:** the extraction endpoint accepts HTML from a trusted upstream service; the Java fetcher enforces source allowlists and network restrictions.
2. **SSRF defense:** URL/domain checks alone are not sufficient. Restrict outbound access to internal addresses at the network layer and protect against DNS rebinding and unsafe redirects.
3. **Respect publisher rights:** technical extractability does not grant permission to store, train on, redistribute, or analyze full text. Process and retain publisher content only when authorized.
4. **Do not republish source full text by default:** public Story pages show SmartNews's own editorial summary, source attribution, and links to original articles.
5. **Evidence and uncertainty:** attach source references to generated claims; mark unsupported or conflicting information instead of presenting it as certain.
6. **Human approval:** AI produces recommendations and drafts; Staff/Admin remain responsible for publication decisions.
7. **Secure configuration:** keep credentials in environment variables or a secret manager; do not log article HTML, sensitive prompts, or API keys.
8. **Operational controls:** set request-size limits, timeouts, concurrency limits, retries, and monitoring; keep inference endpoints private.

## Testing

```bash
python -m pytest -q
```

Recommended automated test coverage:

- Extraction from valid Vietnamese HTML, empty content, short content, and navigation-heavy pages.
- Authentication failure when `X-Internal-API-Key` is missing or invalid.
- Request-size and invalid-URL validation.
- Clustering of same-event vs. different-event article pairs.
- Stable serialization and validation of article IDs in response JSON.
- Summary/comparison outputs with real source references and no fabricated IDs.
- Insufficient-evidence and unavailable-LLM fallback behavior.
- Java-to-Python integration, including timeout and extraction retries.

For model evaluation, use a labeled Vietnamese news sample and report precision/recall or cluster-quality metrics. Do not infer quality from one successful demo.

## Roadmap and Extensibility

The intended platform evolution is:

1. Article text extraction with FastAPI and Trafilatura.
2. Multilingual embedding-based story clustering and editor-reviewed candidates.
3. Source-grounded summaries, key facts, and cross-source comparison.
4. Story Q&A with source references.
5. Automated RSS ingestion and asynchronous processing coordinated by Spring Boot.
6. Quality evaluation, observability, performance tuning, and deployment hardening.

The repository intentionally keeps **collection and publishing in Java** and **text extraction and intelligence in Python**, making it easier to replace individual AI models without rewriting the CMS.

## Related Project

- **SmartNews Backend (Spring Boot):** authentication, article CMS, external-source management, Story CRUD, editorial review, and public APIs.
- **SmartNews Frontend (React):** discovery, Story pages, source cards, and editorial dashboards.

---

**SmartNews — One Story, Many Sources.**
