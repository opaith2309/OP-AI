"""On-demand daily briefing. No writes, no LLM calls, no external actions."""
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from ...core.auth import current_uid
from ...core.config import get_settings
from ...db import get_db
from ..second_brain.service import available, require_access
from .service import build_briefing

router = APIRouter(prefix='/briefing', tags=['briefing'])


@router.get('/status')
def status(response: Response, uid: str = Depends(current_uid)):
    response.headers['Cache-Control'] = 'private, no-store'
    return {'available': get_settings().daily_briefing_enabled and available(uid)}


@router.get('/today')
def today(response: Response, local_date: date | None = None, uid: str = Depends(current_uid), db: Session = Depends(get_db)):
    if not get_settings().daily_briefing_enabled:
        raise HTTPException(403, 'Daily Intelligence Briefing is disabled.')
    require_access(uid)
    response.headers['Cache-Control'] = 'private, no-store'
    return build_briefing(db, uid, local_date or datetime.now(timezone.utc).date())
