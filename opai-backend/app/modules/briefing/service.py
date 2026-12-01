"""Deterministic priorities from saved, owner-scoped workspace records.
A suggestion is never an obligation, deadline, or proof of progress.
Reuse Second Brain's bounded data helpers without changing the existing engine.
"""
from datetime import date, datetime, timezone

from sqlalchemy import select

from ...models import Project, ResumeWorkspace, Subject
from ..second_brain.service import arr, obj, page, short
from ..projects.spec import STEPS


def dated_records(rows, day, field):
    records = []
    for raw in arr(rows)[:500]:
        row = obj(raw)
        try:
            due = date.fromisoformat(row.get('date', ''))
        except (ValueError, TypeError):
            continue
        name = short(row.get(field), 100)
        if name and due >= day:
            records.append({'name': name, 'date': due.isoformat(), 'time': short(row.get('time'), 10), 'days_until': (due - day).days})
    return sorted(records, key=lambda x: (x['date'], x['time'], x['name']))


def build_briefing(db, uid, day):
    planner = obj(page(db, uid, 'opai-today-v1'))
    exams = dated_records(planner.get('exams'), day, 'subject')
    events = dated_records(planner.get('events'), day, 'title')
    study = obj(page(db, uid, 'opai-academics-v1'))
    subjects = db.scalars(select(Subject).where(Subject.user_id == uid).order_by(Subject.name, Subject.id).limit(10)).all()
    active = short(study.get('subject'))
    units = [short(obj(u).get('title'), 80) for u in arr(study.get('units'))[:8]]
    units = [u for u in units if u]
    rows = db.scalars(select(Project).where(Project.user_id == uid).order_by(Project.updated_at.desc(), Project.id).limit(20)).all()
    projects = []
    for p in rows:
        data = obj(p.data)
        layers, done = obj(data.get('layers')), obj(data.get('done'))
        steps = [(sid, label) for sid, label, always in STEPS if always or obj(layers.get(sid)).get('on') is True]
        pending = [label for sid, label in steps if done.get(sid) is not True]
        projects.append({'name': short(p.name, 80) or 'Untitled project', 'completed': len(steps) - len(pending), 'total': len(steps), 'next_step': pending[0] if pending else None})
    workspace = db.get(ResumeWorkspace, uid)
    resume = obj(workspace.data if workspace else page(db, uid, 'opai-resume-v1'))
    role = short(obj(resume.get('target')).get('role'))
    skills = [short(obj(s).get('v'), 80) for s in arr(obj(resume.get('r')).get('skills'))[:8]]
    skills = [s for s in skills if s]
    tracked = len(arr(page(db, uid, 'opai-programs-v1')))
    hackathons = len(arr(page(db, uid, 'opai-hk-saved')))
    lc = obj(planner.get('lc'))
    coding = sum(lc.get(f'{day}:{slot}') is True for slot in ('am4', 'pm12', 'pm8')) if planner else None

    priorities = []
    def add(rank, source, title, reason, href, minutes=None):
        priorities.append({'rank': rank, 'source': source, 'title': title, 'reason': reason, 'href': href, 'suggested_minutes': minutes})

    for x in exams[:3]:
        if x['days_until'] <= 7:
            due = 'Today' if x['days_until'] == 0 else f"In {x['days_until']} day(s)"
            add(0 if x['days_until'] == 0 else 2, 'Today planner', f"Prepare for {x['name']}", f"Saved exam: {x['date']} {x['time']}. {due}.", '/today', 45)
    for x in events[:3]:
        if x['days_until'] == 0:
            add(1, 'Today planner', x['name'], f"Saved calendar event today{(' at ' + x['time']) if x['time'] else ''}.", '/today')
    if active or subjects:
        name = active or short(subjects[0].name, 80)
        if name:
            add(3, 'Academics', f'Review {name}', 'Suggested revision block based on your saved subject.', '/academics', 30)
    if coding is not None and coding < 3:
        add(4, 'Today planner', 'Complete a coding block', f'{3 - coding} of 3 recorded daily LeetCode blocks remain.', '/today', 25)
    for p in projects:
        if p['next_step']:
            add(5, 'Project Studio', f"{p['name']}: {p['next_step']}", f"{p['completed']} of {p['total']} enabled steps marked complete.", '/projects', 30)
            break
    if role or skills:
        add(6, 'Resume Lab', 'Practice a career skill' if not skills else f'Practice {skills[0]}', f'Saved target role: {role}.' if role else 'Based on skills listed in your saved resume.', '/resume', 20)
    if tracked or hackathons:
        add(7, 'Opportunity tracking', 'Review saved opportunities', f'{tracked} saved programs and {hackathons} saved hackathons. Check official deadlines yourself.', '/programs' if tracked else '/hackathons', 15)
    priorities.sort(key=lambda x: x['rank'])
    return {'date': day.isoformat(), 'generated_at': datetime.now(timezone.utc).isoformat(),
            'mode': 'saved-workspace-rules', 'priorities': priorities[:8],
            'exams': exams[:5], 'events': events[:5],
            'academic': {'active_subject': active, 'units': units, 'subject_count_shown': len(subjects)},
            'projects': projects[:5], 'career': {'target_role': role, 'skills': skills},
            'opportunities': {'saved_programs': tracked, 'saved_hackathons': hackathons},
            'coding': {'completed': coding, 'total': 3},
            'has_saved_data': bool(exams or events or active or units or subjects or projects or role or skills or tracked or hackathons or planner)}
