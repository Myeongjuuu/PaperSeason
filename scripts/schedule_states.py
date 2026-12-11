"""Publication states for readers, separate from collector diagnostics.

An absent date does not establish that a phase applies. Include only a small
venue-specific author journey and phases actually mentioned in official data.
"""
from datetime import date

ABSTRACT_VENUES={'SfN','OHBM','COSYNE','CNS*','BCI Meeting'}
ARR_VENUES={'ACL','NAACL','EACL','EMNLP'}
COMMITTEE_STAGES={'peer','peer_end','meta_start','meta_end','reviewer_discussion_end'}

def core_stages(c):
    if c['name'] in ABSTRACT_VENUES:return ['abstract','notification','registration','conference']
    if c['name'] in ARR_VENUES:return ['paper','rebuttal_start','rebuttal_end','meta','commitment','notification','camera','conference']
    if c['name']=='CCN':return ['abstract','paper','short_abstract','notification','conference']
    return ['paper','notification','camera','conference']

def dated(r):
    return bool(r.get('at') or r.get('on') or r.get('date') or r.get('month'))

def build_schedule(c,entry,today=None):
    today=today or date.today().isoformat();records=c.get('milestones',{})
    issues=entry.get('issues',[]);pages=entry.get('pages',[])
    checked=any(p.get('status')=='checked' for p in pages) or entry.get('status')=='synced'
    waiting=entry.get('publication')=='awaiting_schedule'
    meeting=records.get('conference',{});finished=(meeting.get('end') or meeting.get('date') or '9999')<today
    any_submission=any(dated(r) for s,r in records.items() if s in {'paper','abstract','short_abstract','commitment'})
    mentioned=[x['stage'] for x in issues if x.get('reason')=='unannounced']
    keys=list(dict.fromkeys((core_stages(c) if not any_submission else [])+list(records)+mentioned));states={}
    for stage in keys:
        r=records.get(stage,{});problem=[x for x in issues if x.get('stage')==stage]
        if dated(r):state='source_difference' if r.get('conflicting_dates') else 'published'
        elif entry.get('publication')=='submission_closed' and stage in {'paper','abstract'}:state='submission_closed'
        elif any(x.get('reason')=='unannounced' for x in problem):state='not_announced'
        elif problem or r.get('needs_review'):state='official_reference'
        elif finished:continue
        elif waiting or checked:state='not_announced'
        else:state='official_reference'
        states[stage]={'state':state,'audience':'committee' if stage in COMMITTEE_STAGES else 'author','source':r.get('source') or next((x.get('source') for x in problem if x.get('source')),None) or c['source']}
    actual=[s for s,r in records.items() if dated(r)]
    any_submission=any(s in actual for s in {'paper','abstract','short_abstract','commitment'})
    overall='submission_closed' if entry.get('publication')=='submission_closed' else 'dates_published' if any_submission else 'schedule_pending' if waiting or checked else 'official_reference'
    return {'state':overall,'stages':states,'source':c['source'],'checked_at':entry.get('checked_at'),'dates_published':len(actual)}
