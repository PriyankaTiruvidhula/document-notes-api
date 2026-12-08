"""Document Notes API: a small FastAPI service with generated OpenAPI/Swagger docs."""
import os
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from fastapi import FastAPI, HTTPException, Query, status
from pydantic import BaseModel, Field

app = FastAPI(
    title="Document Notes API",
    version="0.1.0",
    description="Store short notes about documents, list and filter them, and ask for a summary. "
    "Interactive docs: /docs (Swagger UI), /redoc, schema: /openapi.json.",
    openapi_tags=[
        {"name": "notes", "description": "Create, read, update and delete notes."},
        {"name": "summary", "description": "Summarise a note (OpenAI if enabled, else a local fallback)."},
    ],
)


class Status(str, Enum):
    open = "open"
    done = "done"


class NoteIn(BaseModel):
    title: str = Field(min_length=1, max_length=120, examples=["Contract review"])
    text: str = Field(min_length=1, max_length=5000, examples=["Check clause 4 and the payment terms."])
    status: Status = Status.open


class NoteUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=120)
    text: Optional[str] = Field(default=None, min_length=1, max_length=5000)
    status: Optional[Status] = None


class Note(NoteIn):
    id: int
    created_at: datetime


class Summary(BaseModel):
    note_id: int
    summary: str
    source: str = Field(description="'openai' or 'local'")


_notes: dict[int, Note] = {}
_next_id = 1


def reset_store() -> None:
    global _next_id
    _notes.clear()
    _next_id = 1


def _summarise(text: str) -> tuple[str, str]:
    """OpenAI only if OPENAI_API_KEY is set and USE_OPENAI=1; otherwise first sentence."""
    if os.getenv("USE_OPENAI") == "1" and os.getenv("OPENAI_API_KEY"):
        try:
            from openai import OpenAI  # optional dependency

            r = OpenAI().chat.completions.create(
                model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                messages=[{"role": "user", "content": f"Summarise in one sentence:\n{text}"}],
            )
            return r.choices[0].message.content.strip(), "openai"
        except Exception:
            pass
    first = text.split(".")[0].strip()
    return (first[:200] + ".") if first else text[:200], "local"


@app.post("/notes", response_model=Note, status_code=status.HTTP_201_CREATED, tags=["notes"])
def create_note(body: NoteIn):
    global _next_id
    note = Note(id=_next_id, created_at=datetime.now(timezone.utc), **body.model_dump())
    _notes[note.id] = note
    _next_id += 1
    return note


@app.get("/notes", response_model=list[Note], tags=["notes"])
def list_notes(status: Optional[Status] = None, q: Optional[str] = Query(None, description="Search title/text"),
               limit: int = Query(50, ge=1, le=200)):
    items = list(_notes.values())
    if status:
        items = [n for n in items if n.status == status]
    if q:
        items = [n for n in items if q.lower() in (n.title + " " + n.text).lower()]
    return items[:limit]


@app.get("/notes/{note_id}", response_model=Note, tags=["notes"], responses={404: {"description": "Note not found"}})
def get_note(note_id: int):
    if note_id not in _notes:
        raise HTTPException(404, "Note not found")
    return _notes[note_id]


@app.patch("/notes/{note_id}", response_model=Note, tags=["notes"], responses={404: {"description": "Note not found"}})
def update_note(note_id: int, body: NoteUpdate):
    if note_id not in _notes:
        raise HTTPException(404, "Note not found")
    updated = _notes[note_id].model_copy(update=body.model_dump(exclude_unset=True))
    _notes[note_id] = updated
    return updated


@app.delete("/notes/{note_id}", status_code=204, tags=["notes"], responses={404: {"description": "Note not found"}})
def delete_note(note_id: int):
    if _notes.pop(note_id, None) is None:
        raise HTTPException(404, "Note not found")


@app.get("/notes/{note_id}/summary", response_model=Summary, tags=["summary"],
         responses={404: {"description": "Note not found"}})
def summarise_note(note_id: int):
    if note_id not in _notes:
        raise HTTPException(404, "Note not found")
    s, src = _summarise(_notes[note_id].text)
    return Summary(note_id=note_id, summary=s, source=src)
