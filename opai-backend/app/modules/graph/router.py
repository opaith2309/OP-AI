"""Private graph endpoints; no writes or additional provider charges."""
from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session
from ...core.auth import current_uid
from ...db import get_db
from .service import available, require_access, build

router=APIRouter(prefix='/knowledge-graph',tags=['knowledge-graph'])

@router.get('/status')
def status(response: Response, uid: str=Depends(current_uid)):
    response.headers['Cache-Control']='private, no-store'
    return {'available':available(uid)}

@router.get('')
def graph(response: Response, uid: str=Depends(current_uid), db: Session=Depends(get_db)):
    require_access(uid)
    response.headers['Cache-Control']='private, no-store'
    return build(db,uid)
