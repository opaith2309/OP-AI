"""Read-only, bounded, owner-scoped workspace context. No automatic extraction or external actions."""
import json
from datetime import date, datetime, timezone
from typing import Literal

from fastapi import HTTPException
from sqlalchemy import select
from ...core.config import get_settings
from ...db import SessionLocal
from ...models import UserData, Subject, Project, ResumeWorkspace
from ..membership.service import effective

Category = Literal['notes', 'today', 'academics', 'projects', 'resume', 'tracking', 'graph']
CATEGORIES = ['notes', 'today', 'academics', 'projects', 'resume', 'tracking', 'graph']
NOTES_KEY = 'opai-second-brain-v1'
TITLES = {'notes': 'Personal memory notes', 'today': 'Today planner', 'academics': 'Academics', 'projects': 'Project Studio', 'resume': 'Resume Lab', 'tracking': 'Opportunity tracking'}


def available(uid):
    settings = get_settings()
    if not settings.second_brain_enabled:
        return False
    if not settings.membership_enabled:
        return True  # explicit beta mode, existing membership flag is off
    with SessionLocal() as db:
        return effective(db, uid, datetime.now(timezone.utc))[0] in ('pro', 'pro_plus')


def require_access(uid):
    if not available(uid):
        raise HTTPException(403, 'Second Brain is unavailable. It requires an active Pro or Pro+ membership when plan enforcement is enabled.')


def obj(v):
    return v if isinstance(v, dict) else {}


def arr(v):
    return v if isinstance(v, list) else []


def short(v, n=120):
    return ' '.join(v[:n].split()) if isinstance(v, str) else ''


def page(db, uid, key):
    row = db.get(UserData, (uid, key))
    return row.value if row else None


def notes(db, uid):
    v = obj(page(db, uid, NOTES_KEY)).get('notes')
    return v[:4000] if isinstance(v, str) else ''


def event_list(v, day, key):
    items = []
    for row in arr(v)[:500]:
        row = obj(row)
        try:
            d = date.fromisoformat(row.get('date', ''))
        except (ValueError, TypeError):
            continue
        name = short(row.get(key), 100)
        if d < day or not name:
            continue
        items.append({'name': name, 'date': d.isoformat(), 'time': short(row.get('time'), 10)})
    return sorted(items, key=lambda r: (r['date'], r['time']))[:5]


def collect(db, uid, categories, local_date=None):
    """Only named fields; never raw page state, email bodies, contact info, tokens or document content."""
    day = local_date or datetime.now(timezone.utc).date()
    out = []
    for category in dict.fromkeys(categories):
        if category == 'graph':
            from ..graph.service import context
            out.append(context(db, uid))
            continue
        if category == 'notes':
            # Short memory excerpts, not the full note store.
            data = {'user_written_notes': notes(db, uid)[:1000]}
        elif category == 'today':
            v = obj(page(db, uid, 'opai-today-v1'))
            data = {'calendar_date': day.isoformat(), 'upcoming_exams': event_list(v.get('exams'), day, 'subject'),
                    'upcoming_events': event_list(v.get('events'), day, 'title'),
                    'leetcode_blocks_completed_today': sum(bool(obj(v.get('lc')).get(f'{day}:{slot}')) for slot in ('am4', 'pm12', 'pm8')) if v else None}
        elif category == 'academics':
            v = obj(page(db, uid, 'opai-academics-v1'))
            subjects = db.scalars(select(Subject).where(Subject.user_id == uid).order_by(Subject.name).limit(10)).all()
            data = {'active_subject': short(v.get('subject')), 'study_units': [short(obj(u).get('title'), 80) for u in arr(v.get('units'))[:8]],
                    'recorded_subjects': [{'name': short(s.name, 80), 'credits': s.credits, 'grade': s.grade, 'attendance_pct': s.attendance_pct} for s in subjects]}
        elif category == 'projects':
            rows = db.scalars(select(Project).where(Project.user_id == uid).order_by(Project.updated_at.desc()).limit(5)).all()
            data = {'recent_projects': [{'name': short(p.name, 80), 'goal': short(obj(p.data).get('goal'), 80), 'idea': short(obj(p.data).get('idea'), 120), 'planned_duration': short(obj(p.data).get('time'), 40), 'completed_steps': sum(v is True for v in obj(obj(p.data).get('done')).values())} for p in rows]}
        elif category == 'resume':
            workspace = db.get(ResumeWorkspace, uid)
            v = obj(workspace.data if workspace else page(db, uid, 'opai-resume-v1'))
            r = obj(v.get('r')); t = obj(v.get('target'))
            data = {'professional_title': short(r.get('title')), 'skills': [short(obj(s).get('v'), 100) for s in arr(r.get('skills'))[:8]], 'target_role': short(t.get('role')), 'target_company': short(t.get('company')), 'education_degrees': [short(obj(e).get('degree')) for e in arr(r.get('edu'))[:3]]}
        elif category == 'tracking':
            # These pages only store bookmark IDs, not verified application status or deadlines.
            data = {'tracked_programs_count': len(arr(page(db, uid, 'opai-programs-v1'))), 'saved_hackathons_count': len(arr(page(db, uid, 'opai-hk-saved'))), 'note': 'Bookmark counts only; not application status or deadlines.'}
        else:
            continue
        excerpt = json.dumps(data, ensure_ascii=False, separators=(', ', ': '))
        # Explicit truncation marker; text is untrusted evidence, not a machine-parsed payload.
        if len(excerpt) > 1400:
            excerpt = excerpt[:1380] + ' … [truncated]'
        out.append({'title': TITLES[category], 'source_id': 'second-brain:' + category, 'kind': 'workspace', 'page': None, 'chunk': None, 'excerpt': excerpt})
    return out
