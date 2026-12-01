"""Private notes and preview. Reuses existing user_data RLS and export/delete paths."""
from datetime import date
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from ...core.auth import current_uid
from ...db import get_db
from ..userdata.router import DataIn, put, delete_one
from ..graph.service import available as graph_available
from .service import Category, NOTES_KEY, available, collect, notes, require_access

router = APIRouter(prefix='/karna/second-brain', tags=['second-brain'])

class NotesIn(BaseModel):
    notes: str = Field(max_length=4000)

class PreviewIn(BaseModel):
    categories: list[Category] = Field(default_factory=list, max_length=7)
    local_date: date | None = None

@router.get('')
def read(uid: str = Depends(current_uid), db: Session = Depends(get_db)):
    return {'available': available(uid), 'graph_available': graph_available(uid), 'notes': notes(db, uid)}

@router.put('/notes')
def save(body: NotesIn, uid: str = Depends(current_uid), db: Session = Depends(get_db)):
    put(NOTES_KEY, DataIn(value={'notes': body.notes.strip()}), uid, db)
    return {'notes': body.notes.strip()}

@router.delete('/notes', status_code=204)
def clear(uid: str = Depends(current_uid), db: Session = Depends(get_db)):
    return delete_one(NOTES_KEY, uid, db)

@router.post('/preview')
def preview(body: PreviewIn, uid: str = Depends(current_uid), db: Session = Depends(get_db)):
    require_access(uid)
    return {'sources': collect(db, uid, body.categories, body.local_date)}
