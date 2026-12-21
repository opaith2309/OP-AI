"""Read-only graph of explicitly recorded relationships, scoped to the authenticated owner.
No graph database, writes, external calls, semantic assertions or automatic publishing."""
import hashlib
import json
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from sqlalchemy import select
from fastapi import HTTPException
from ...core.config import get_settings
from ...db import SessionLocal
from ...models import Subject, Project, Document, KnowledgeSource, ResumeWorkspace
from ..membership.service import effective
from ..second_brain.service import obj, arr, short, page
from ..radar.service import catalog, saved_ids

GROUPS = {'skill':'Skills','subject':'Subjects','project':'Projects','paper':'Research papers',
          'unit':'Study units','exam':'Exams','topic':'Research topic','document':'Documents','knowledge':'KARNA library',
          'professor':'Selected professors','area':'Directory areas','opportunity':'Saved opportunities','goal':'Career goals'}
AREAS = {'ml':'AI / ML','systems':'Systems','cv':'Vision','nlp':'NLP','data':'Data','robotics':'Robotics','other':'Other'}


def access(uid):
    s = get_settings()
    if not s.knowledge_graph_enabled:
        return {'available': False, 'reason': 'disabled'}
    if not s.membership_enabled:
        return {'available': True, 'plan': 'beta', 'reason': None}
    with SessionLocal() as db:
        plan = effective(db, uid, datetime.now(timezone.utc))[0]
    return {'available': plan == 'pro_plus', 'plan': plan,
            'reason': None if plan == 'pro_plus' else 'membership_required'}


def available(uid):
    return access(uid)['available']


def require_access(uid):
    if not available(uid):
        raise HTTPException(403, 'Personal Knowledge Graph is disabled or requires Pro+ membership.')


@lru_cache(maxsize=1)
def professors():
    return json.loads(Path(__file__).with_name('professors.json').read_text(encoding='utf-8'))


def normalized(s):
    return ' '.join(s.casefold().split())


def build(db, uid):
    nodes, edges = {}, {}
    def node(kind, label, source, identity=None):
        label = short(label, 160)
        if not label:
            return None
        key = kind + ':' + str(identity if identity is not None else normalized(label))
        ident = hashlib.sha256(key.encode()).hexdigest()[:24]
        if ident not in nodes:
            nodes[ident] = {'id':ident,'kind':kind,'label':label,'source':source}
        return ident
    def link(a,b,relation,source):
        if a and b and a != b:
            edges[(a,b,relation)] = {'source':a,'target':b,'relation':relation,'evidence':source}
    workspace = db.get(ResumeWorkspace, uid)
    resume = obj(workspace.data if workspace else page(db,uid,'opai-resume-v1'))
    skills = {}
    for item in arr(obj(resume.get('r')).get('skills'))[:20]:
        name = short(obj(item).get('v'),100)
        if name:
            skills[normalized(name)] = node('skill',name,'Resume Lab')
    goal = node('goal',obj(resume.get('target')).get('role'),'Resume Lab')
    for sid in skills.values():
        link(goal,sid,'listed alongside','Same saved resume; not a verified qualification or requirement')
    subjects = {}
    for s in db.scalars(select(Subject).where(Subject.user_id==uid).order_by(Subject.name,Subject.id).limit(20)):
        subjects.setdefault(normalized(s.name), []).append(node('subject',s.name,'Academics',s.id))
    study=obj(page(db,uid,'opai-academics-v1'))
    active=short(study.get('subject'),160)
    if active:
        candidates=subjects.get(normalized(active),[])
        subject=candidates[0] if len(candidates)==1 else node('subject',active,'Active Academics workspace')
        for item in arr(study.get('units'))[:12]:
            unit=node('unit',obj(item).get('title'),'Academics',active+':'+short(obj(item).get('title'),160))
            link(subject,unit,'study unit','Active subject and units in saved Academics workspace')
    for item in arr(obj(page(db,uid,'opai-today-v1')).get('exams'))[:15]:
        item=obj(item); name=short(item.get('subject'),160)
        if not name: continue
        exam=node('exam',name+' '+short(item.get('date'),10),'Today planner',name+':'+short(item.get('date'),10))
        candidates=subjects.get(normalized(name),[])
        if len(candidates)==1:
            link(candidates[0],exam,'exam for matching subject','Exact normalized name match in saved subject and exam records')
    for p in db.scalars(select(Project).where(Project.user_id==uid).order_by(Project.updated_at.desc(),Project.id).limit(15)):
        pid = node('project',p.name,'Project Studio',p.id)
        for layer in obj(obj(p.data).get('layers')).values():
            layer = obj(layer)
            if layer.get('on') is not True:
                continue
            for pick in arr(layer.get('picks'))[:12]:
                value = short(pick,100)
                if value and normalized(value) in skills:
                    link(pid,skills[normalized(value)],'selected stack matches listed skill','Exact normalized match in saved project stack and Resume Lab')
    research = obj(page(db,uid,'opai-research-v1'))
    topic = node('topic',research.get('topic'),'Research Studio')
    for item in arr(research.get('papers'))[:20]:
        item=obj(item); pid=node('paper',item.get('title'),'Research Studio',short(item.get('id'),64) or None)
        link(topic,pid,'saved in research workspace','Same research workspace; relevance not independently verified')
    for d in db.execute(select(Document.id,Document.filename).where(Document.user_id==uid,Document.status=='ready').order_by(Document.created_at.desc(),Document.id).limit(15)):
        node('document',d.filename,'Private storage',d.id)
    for k in db.execute(select(KnowledgeSource.id,KnowledgeSource.title).where(KnowledgeSource.user_id==uid).order_by(KnowledgeSource.created_at.desc(),KnowledgeSource.id).limit(15)):
        node('knowledge',k.title,'KARNA library',k.id)
    directory=professors()
    for ident in arr(obj(page(db,uid,'opai-iitmail-v1')).get('sel'))[:15]:
        if not isinstance(ident,str) or ident not in directory:
            continue
        name,inst,area=directory[ident]
        p=node('professor',name+' · '+inst,'IIT Mail selection',ident)
        a=node('area',AREAS.get(area,'Other'),'IIT Mail catalog')
        link(p,a,'catalog area','Existing directory classification; not verified current affiliation or interest')
    saved=saved_ids(db,uid)
    saved |= {'program:'+s for s in arr(page(db,uid,'opai-programs-v1'))[:500] if isinstance(s,str)}
    saved |= {'event:'+s for s in arr(page(db,uid,'opai-hk-saved'))[:500] if isinstance(s,str)}
    for entry in [e for e in catalog()['entries'] if e.get('id') in saved][:15]:
        node('opportunity',entry.get('name') or entry.get('title'),'Saved catalog listing',entry.get('id'))
    return {'nodes':list(nodes.values()),'edges':list(edges.values()),'groups':GROUPS,
            'notice':'Bounded snapshot of saved records. Only explicit associations and exact stack matches are edges; no inferred expertise, eligibility or live vacancies.'}


def context(db, uid):
    require_access(uid)
    g=build(db,uid)
    by_id={n['id']:n for n in g['nodes']}
    # Bound the provider context; omit raw record IDs, document contents, notes, emails and grades.
    facts=[{'from':by_id[e['source']]['label'],'relation':e['relation'],'to':by_id[e['target']]['label'],'evidence':e['evidence']} for e in g['edges'][:12]]
    payload={'relationships':facts,'record_labels':[{'kind':n['kind'],'label':n['label']} for n in g['nodes'][:30]],'notice':g['notice']}
    excerpt=json.dumps(payload,ensure_ascii=False)
    if len(excerpt)>4500:
        while len(excerpt)>4500 and payload['record_labels']:
            payload['record_labels'].pop(); excerpt=json.dumps(payload,ensure_ascii=False)
        while len(excerpt)>4500 and payload['relationships']:
            payload['relationships'].pop(); excerpt=json.dumps(payload,ensure_ascii=False)
    return {'title':'Personal Knowledge Graph','source_id':'second-brain:graph','kind':'workspace','page':None,'chunk':None,'excerpt':excerpt}
