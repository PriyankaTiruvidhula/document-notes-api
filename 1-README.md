# Document Notes API

Small FastAPI service with generated OpenAPI/Swagger docs. AI-assisted learning prototype: in-memory storage only, no authentication, not production code, and not independent past work.

## Run
    python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
    uvicorn main:app --reload
Open http://127.0.0.1:8000/docs (Swagger UI), /redoc, /openapi.json.

## Endpoints
- POST /notes (201) create; GET /notes list (filters: status, q, limit); GET/PATCH/DELETE /notes/{id}; GET /notes/{id}/summary
- Validation (Pydantic) returns 422; missing notes return 404 (documented in the schema).
- Summary uses the OpenAI API only when USE_OPENAI=1 and OPENAI_API_KEY are set (OpenAI path NOT tested here, no key used); otherwise first sentence.

## Walkthrough: where OpenAPI comes from
FastAPI builds /openapi.json from the route decorators, type hints and Pydantic models (NoteIn, Note, Summary), tags and the `responses=` entries. Swagger UI at /docs reads that file and lets you try each endpoint.

## Tests
    pytest -q   # 7 tests: CRUD, validation, filter/search, 404s, local summary, OpenAPI schema and /docs page
Not covered: OpenAI path, concurrency, persistence.
