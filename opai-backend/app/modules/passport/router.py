"""Student-controlled public portfolio. Public reads never join private source records."""
from datetime import datetime, timezone
from typing import Annotated, Literal
from urllib.parse import urlsplit
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field, StringConstraints, field_validator
from sqlalchemy import select, update, delete
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from ...core.auth import current_uid
from ...core.config import get_settings
from ...db import get_db, get_db_server, SessionLocal
from ...models import ResumeWorkspace, Project, UserData
from ..membership.service import effective
from .models import StudentPassport

router = APIRouter(prefix='/passport', tags=['student passport'])
Short = Annotated[str, StringConstraints(max_length=120)]
Handle = Annotated[str, StringConstraints(pattern=r'^[a-z0-9][a-z0-9-]{1,38}[a-z0-9]$')]

class Link(BaseModel):
    label: Short
    url: str = Field(max_length=500)

    @field_validator('url')
    @classmethod
    def safe_url(cls, v):
        try:
            p = urlsplit(v)
            if p.scheme != 'https' or not p.hostname or p.username or p.password or any(c.isspace() for c in v) or '\\' in v:
                raise ValueError()
        except ValueError:
            raise ValueError('Use an HTTPS link without credentials.') from None
        return v

class Entry(BaseModel):
    title: Short
    detail: str = Field(default='', max_length=600)

class Portfolio(BaseModel):
    name: Short = ''
    headline: str = Field(default='', max_length=160)
    institution: Short = ''
    graduation: str = Field(default='', pattern=r'^(\d{4})?$')
    bio: str = Field(default='', max_length=1200)
    skills: list[Short] = Field(default_factory=list, max_length=30)
    education: list[Entry] = Field(default_factory=list, max_length=10)
    projects: list[Entry] = Field(default_factory=list, max_length=15)
    experience: list[Entry] = Field(default_factory=list, max_length=10)
    achievements: list[Entry] = Field(default_factory=list, max_length=15)
    certifications: list[Entry] = Field(default_factory=list, max_length=15)
    research: list[Entry] = Field(default_factory=list, max_length=15)
    links: list[Link] = Field(default_factory=list, max_length=10)
    theme: Literal['classic','midnight','paper'] = 'classic'

class DraftIn(BaseModel):
    revision: int = Field(ge=0)
    portfolio: Portfolio

class PublishIn(DraftIn):
    handle: Handle
    consent: Literal[True]

class RevisionIn(BaseModel):
    revision: int = Field(ge=0)


def enabled():
    if not get_settings().student_passport_enabled:
        raise HTTPException(403, 'Student Passport is disabled.')


def premium(db, uid):
    return not get_settings().membership_enabled or effective(db,uid,datetime.now(timezone.utc))[0] in ('pro','pro_plus')


def view(row, db, uid):
    return {'portfolio': row.draft if row else Portfolio().model_dump(), 'revision': row.revision if row else 0,
            'published_handle': row.handle if row else None, 'published_snapshot': row.published if row else None,
            'premium_themes': premium(db,uid)}


def write(db, uid, body, publish=False):
    row = db.get(StudentPassport, uid)
    if (row.revision if row else 0) != body.revision:
        raise HTTPException(409, 'Your workspace changed. Reload before saving.')
    data = body.portfolio.model_dump()
    values = {'draft':data,'revision':body.revision+1,'updated_at':datetime.now(timezone.utc)}
    if publish:
        if not body.portfolio.name.strip():
            raise HTTPException(422, 'Add a public display name first.')
        if body.portfolio.theme != 'classic' and not premium(db,uid):
            raise HTTPException(403,'Premium themes require Pro or Pro+.')
        values.update(handle=body.handle,published=data)
    try:
        if row:
            changed = db.execute(update(StudentPassport).where(StudentPassport.user_id==uid, StudentPassport.revision==body.revision).values(**values))
            if changed.rowcount != 1:
                raise HTTPException(409, 'Your workspace changed. Reload before saving.')
        else:
            db.add(StudentPassport(user_id=uid, **values))
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409,'That public handle is unavailable or your workspace changed. Reload or choose another handle.') from None
    db.expire_all()
    return view(db.get(StudentPassport,uid),db,uid)

@router.get('/workspace')
def read(uid: str=Depends(current_uid), db: Session=Depends(get_db_server)):
    enabled()
    return view(db.get(StudentPassport,uid),db,uid)

@router.put('/workspace')
def save(body: DraftIn, uid: str=Depends(current_uid), db: Session=Depends(get_db_server)):
    enabled()
    return write(db,uid,body)

@router.post('/publish')
def publish(body: PublishIn, uid: str=Depends(current_uid), db: Session=Depends(get_db_server)):
    enabled()
    return write(db,uid,body,True)

@router.post('/unpublish')
def unpublish(body: RevisionIn, uid: str=Depends(current_uid), db: Session=Depends(get_db_server)):
    row = db.get(StudentPassport,uid)
    if row:
        changed=db.execute(update(StudentPassport).where(StudentPassport.user_id==uid, StudentPassport.revision==body.revision).values(handle=None,published=None,revision=body.revision+1,updated_at=datetime.now(timezone.utc)))
        if changed.rowcount!=1:
            raise HTTPException(409,'Your workspace changed. Reload before unpublishing.')
        db.commit(); db.expire_all()
    return view(db.get(StudentPassport,uid),db,uid)

@router.delete('/workspace',status_code=204)
def clear(uid: str=Depends(current_uid), db: Session=Depends(get_db_server)):
    db.execute(delete(StudentPassport).where(StudentPassport.user_id==uid)); db.commit()
    return Response(status_code=204)

@router.get('/public/{handle}')
def public(handle: Handle,response: Response):
    response.headers['X-Robots-Tag']='noindex, nofollow'
    response.headers['Cache-Control']='no-store'
    if not get_settings().student_passport_enabled:
        raise HTTPException(404,'Portfolio unavailable.')
    with SessionLocal() as db:
        row=db.scalar(select(StudentPassport).where(StudentPassport.handle==handle))
        if not row or not row.published:
            raise HTTPException(404,'Portfolio unavailable.')
        # Strict schema serialization excludes owner UUID and all private records.
        return {'handle':handle,'portfolio':Portfolio.model_validate(row.published).model_dump()}


def obj(v): return v if isinstance(v,dict) else {}
def arr(v): return v if isinstance(v,list) else []
def short(v,n=120): return v.strip()[:n] if isinstance(v,str) else ''

@router.get('/suggestions')
def suggestions(uid: str=Depends(current_uid), db: Session=Depends(get_db)):
    enabled()
    # Deliberately omit contact details, grades, chats, drafts and unpublished research excerpts.
    resume=db.get(ResumeWorkspace,uid)
    legacy=db.get(UserData,(uid,'opai-resume-v1')) if not resume else None
    r=obj(obj(resume.data if resume else legacy.value if legacy else {}).get('r'))
    projects=db.scalars(select(Project).where(Project.user_id==uid).order_by(Project.updated_at.desc()).limit(15)).all()
    return {'headline':short(r.get('title'),160),'skills':[short(obj(s).get('v')) for s in arr(r.get('skills'))[:30] if short(obj(s).get('v'))],
            'education':[{'title':short(obj(e).get('degree')),'detail':short(obj(e).get('school'),600)} for e in arr(r.get('edu'))[:10] if short(obj(e).get('degree'))],
            'projects':[{'title':short(p.name),'detail':''} for p in projects if short(p.name)]}

@router.get('/qr')
def qr(uid: str=Depends(current_uid), db: Session=Depends(get_db_server)):
    """Generate locally: no public URL is sent to a third-party QR service."""
    import base64
    import io
    import qrcode
    from qrcode.image.svg import SvgPathFillImage
    enabled()
    row=db.get(StudentPassport,uid)
    if not row or not row.handle or not row.published:
        raise HTTPException(404,'Publish your portfolio first.')
    url=f'{get_settings().frontend_url.rstrip("/")}/u/{row.handle}'
    code=qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M,box_size=8,border=4)
    code.add_data(url); code.make(fit=True)
    buf=io.BytesIO(); code.make_image(image_factory=SvgPathFillImage).save(buf)
    return {'url':url,'svg_base64':base64.b64encode(buf.getvalue()).decode('ascii')}
