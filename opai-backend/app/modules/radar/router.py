"""Opportunity discovery, using existing catalog and optional private profile context."""
from datetime import datetime, timezone
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from ...core.auth import current_uid
from ...core.config import get_settings
from ...db import get_db
from ..membership.service import effective
from .service import current_day, search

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
    paid = not s.membership_enabled or effective(db, uid, datetime.now(timezone.utc))[0] in ('pro','pro_plus')
    return {'available':s.opportunity_radar_enabled,'personalization':s.opportunity_radar_enabled and paid}

@router.post('/search')
def find(body: SearchIn, response: Response, uid: str = Depends(current_uid), db: Session = Depends(get_db)):
    access = status(response, uid, db)
    if not access['available']:
        raise HTTPException(403,'Opportunity Radar is disabled.')
    if body.use_resume and not access['personalization']:
        raise HTTPException(403,'Resume-based matching requires Pro or Pro+ when memberships are enabled.')
    return search(db,uid,current_day(),**body.model_dump())
