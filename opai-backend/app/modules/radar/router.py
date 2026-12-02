"""Opportunity discovery, using existing catalog and optional private profile context."""
from datetime import datetime, timezone
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from ...core.auth import current_uid
from ...core.config import get_settings
from ...db import get_db, SessionLocal
from ..membership.service import effective
from .service import current_day, search, catalog, saved_ids, RADAR_KEY
from ..userdata.router import DataIn, put
from sqlalchemy import text

router = APIRouter(prefix='/radar', tags=['radar'])

class SearchIn(BaseModel):
    interests: str = Field(default='', max_length=300)
    use_resume: bool = False
    kind: Literal['all','oss','contest','learning','startup','hackathon','icpc'] = 'all'
    include_past: bool = False
    saved_only: bool = False

@router.get('/status')
def status(response: Response, uid: str = Depends(current_uid), db: Session = Depends(get_db)):
    s = get_settings()
    response.headers['Cache-Control'] = 'private, no-store'
    paid = not s.membership_enabled
    if s.opportunity_radar_enabled and s.membership_enabled:
        # Membership tables are server-only: never read them under authenticated RLS.
        with SessionLocal() as server:
            paid = effective(server, uid, datetime.now(timezone.utc))[0] in ('pro','pro_plus')
    return {'available':s.opportunity_radar_enabled,'personalization':s.opportunity_radar_enabled and paid}

@router.post('/search')
def find(body: SearchIn, response: Response, uid: str = Depends(current_uid), db: Session = Depends(get_db)):
    access = status(response, uid, db)
    if not access['available']:
        raise HTTPException(403,'Opportunity Radar is disabled.')
    if body.use_resume and not access['personalization']:
        raise HTTPException(403,'Resume-based matching requires Pro or Pro+ when memberships are enabled.')
    return search(db,uid,current_day(),**body.model_dump())


class ShortlistIn(BaseModel):
    id: str = Field(min_length=1, max_length=120)
    saved: bool

@router.put('/shortlist')
def update_shortlist(body: ShortlistIn, response: Response, uid: str = Depends(current_uid), db: Session = Depends(get_db)):
    if not get_settings().opportunity_radar_enabled:
        raise HTTPException(403, 'Opportunity Radar is disabled.')
    if body.id not in {entry['id'] for entry in catalog()['entries']}:
        raise HTTPException(404, 'Opportunity not found in the catalog.')
    if db.bind.dialect.name == 'postgresql':
        db.execute(text('select pg_advisory_xact_lock(hashtextextended(:key, 0))'), {'key':'opai-radar:'+uid})
    else:
        db.execute(text('BEGIN IMMEDIATE'))
    ids = saved_ids(db, uid)
    if body.saved:
        ids.add(body.id)
    else:
        ids.discard(body.id)
    ids = sorted(ids)
    put(RADAR_KEY, DataIn(value=ids), uid, db)
    response.headers['Cache-Control'] = 'private, no-store'
    return {'saved_ids': ids, 'saved_count': len(ids)}
