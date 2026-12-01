"""Read-only catalog ranking. No external requests or eligibility guarantees."""
import json
import re
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

from ...models import ResumeWorkspace
from ..second_brain.service import arr, obj, page, short

RADAR_KEY = 'opai-radar-saved-v1'
STOP = set('the and for with from into your you are this that will can have about a an of to in on is or as by at be it'.split())
ALIASES = {'artificial intelligence':'ai', 'machine learning':'ml', 'open source':'oss', 'open-source':'oss', 'software development':'software', 'user experience':'ux', 'computer vision':'cv', 'natural language processing':'nlp'}


def tokens(s):
    s = s.casefold()
    for phrase, word in ALIASES.items():
        s = s.replace(phrase, word)
    return set(re.findall(r'[a-z0-9][a-z0-9+#.]*', s)) - STOP


@lru_cache(maxsize=1)
def catalog():
    return json.loads(Path(__file__).with_name('catalog.json').read_text(encoding='utf-8'))


def current_day():
    # The legacy catalog primarily describes Indian student opportunities.
    return datetime.now(timezone(timedelta(hours=5, minutes=30))).date()


def parse_day(value):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        return None


def window_status(row, day):
    windows = []
    for w in row.get('windows', []):
        end, start = parse_day(w.get('e')), parse_day(w.get('s'))
        if end is None or (start and start > end):
            continue
        if end < day:
            state = 'past'
        elif w.get('sure') is False:
            state = 'estimated'
        elif start and start > day and not w.get('ns'):
            state = 'upcoming_listed'
        elif end == day:
            state = 'deadline_today_check'
        else:
            state = 'date_listed_check'
        windows.append((state, end, w))
    priority = {'deadline_today_check':0,'date_listed_check':1,'upcoming_listed':2,'estimated':3,'past':4}
    if windows:
        state, end, w = min(windows, key=lambda x: (priority[x[0]], x[1] if x[0]!='past' else -x[1].toordinal()))
        return {'status':state, 'deadline':end.isoformat(), 'days_until':(end-day).days,'window_label':w.get('l',''), 'date_confidence':'estimated' if w.get('sure') is False else 'catalog only'}
    return {'status':'recurring_check' if row.get('recurring') else 'unknown', 'deadline':None,'days_until':None,'window_label':'','date_confidence':'unknown'}


def resume_context(db, uid):
    workspace = db.get(ResumeWorkspace, uid)
    resume = obj(workspace.data if workspace else page(db, uid, 'opai-resume-v1'))
    skills = [short(obj(s).get('v'),80) for s in arr(obj(resume.get('r')).get('skills'))[:12]]
    return {'skills':[s for s in skills if s], 'target_role':short(obj(resume.get('target')).get('role'),100)}


def saved_ids(db, uid):
    return {s for s in arr(page(db, uid, RADAR_KEY))[:500] if isinstance(s,str)}


def search(db, uid, day, interests='', use_resume=False, kind='all', include_past=False, saved_only=False):
    cat = catalog()
    profile = resume_context(db, uid) if use_resume else {'skills':[], 'target_role':''}
    terms = tokens(' '.join([interests, profile['target_role'], *profile['skills']]))
    saved = saved_ids(db, uid)
    tracked = {'program:'+s for s in arr(page(db,uid,'opai-programs-v1'))[:500] if isinstance(s,str)} | {'event:'+s for s in arr(page(db,uid,'opai-hk-saved'))[:500] if isinstance(s,str)}
    results = []
    for entry in cat['entries']:
        if kind != 'all' and entry['kind'] != kind:
            continue
        if saved_only and entry['id'] not in saved and entry['id'] not in tracked:
            continue
        status = window_status(entry, day)
        if status['status'] == 'past' and not (include_past or saved_only):
            continue
        matched = sorted(terms & tokens(' '.join([entry['kind'],entry['title'],entry['summary'],entry['eligibility']])))[:10]
        # These are keyword matches, not a probability of selection or eligibility.
        url = entry.get('url','')
        if urlsplit(url).scheme != 'https' or not urlsplit(url).hostname:
            url = ''
        results.append({**entry, **status, 'url':url,'match_terms':matched,'saved':entry['id'] in saved,'tracked_elsewhere':entry['id'] in tracked})
    rank = {'deadline_today_check':0,'date_listed_check':1,'upcoming_listed':2,'estimated':3,'recurring_check':4,'unknown':5,'past':6}
    results.sort(key=lambda r: (r['status']=='past', -len(r['match_terms']),rank[r['status']],r['deadline'] or '9999',r['title']))
    return {'as_of':day.isoformat(),'source':cat['snapshot_label'],'catalog_size':len(cat['entries']),'profile_used':use_resume,'profile':profile,'results':results,'saved_count':len(saved),'saved_ids':sorted(saved),'live_verified':False}
