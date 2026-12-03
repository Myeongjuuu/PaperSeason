"""Sync explicit official-table dates; monitor all other sources without guessing.

No estimated dates, no inferred midnight for date-only announcements.
Run: python scripts/sync_dates.py [--offline] [--only iclr27,icml27]
"""
import argparse
from datetime import date, datetime, timezone
from html.parser import HTMLParser
import hashlib
from html import unescape
import json
from pathlib import Path
import re
import time
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from official_adapters import CUSTOM_SOURCES, extract_custom
from workshop_adapters import WORKSHOPS, extract_workshop

ROOT = Path(__file__).resolve().parents[1]
STAGES = [
    ('cfp', 'CFP 공개', '준비'), ('profile', 'OpenReview 프로필 등록', '준비'),
    ('abstract', '초록 제출', '제출'), ('paper', '본논문 제출', '제출'),
    ('paper_update', '논문 수정 마감', '제출'), ('supplement', '추가 자료 제출', '제출'), ('desk', '사전 심사 / Phase 1', '심사'),
    ('peer', '논문 심사', '심사'), ('reviews', '리뷰 공개', '심사'),
    ('rebuttal_start', 'Rebuttal 시작', '심사'), ('rebuttal_end', 'Rebuttal 마감', '심사'),
    ('discussion_start', '저자·리뷰어 토론 시작', '심사'), ('discussion_end', '저자·리뷰어 토론 마감', '심사'),
    ('meta_start', '메타리뷰 시작', '심사'), ('meta', '메타리뷰 공개 / 종료', '심사'),
    ('reviewer_discussion_end', '리뷰어·AC 토론 마감', '심사'),
    ('commitment', 'ARR 커밋', '결과'), ('notification', '채택 결과 발표', '결과'),
    ('camera', '최종 논문 제출', '결과'), ('registration', '저자 등록', '발표'),
    ('poster', '포스터·영상 제출', '발표'), ('conference', '학회 개최', '발표'),
    ('proceedings', '논문집 출판', '발표')]

# Whole-label matches, explicitly limited to the main-paper section.
RULES = {
    'abstract': r'(?:paper )?abstract(?: submission)? deadline',
    'paper': r'(?:full )?paper(?: submission)? deadline',
    'supplement': r'(?:supplementary|supplemental) (?:materials?|material submission) deadline',
    'profile': r'suggested openreview account creation deadline',
    'desk': r'first.stage rejection notification',
    'reviews': r'reviews released(?: to authors)?',
    'discussion_start': r'author[ +\-]+reviewer(?:[ +\-]+ac)? discussion (?:period )?(?:begins|starts)',
    'discussion_end': r'author[ +\-]+reviewer(?:[ +\-]+ac)? discussion (?:period )?ends',
    'rebuttal_end': r'(?:author )?rebuttals? due|author response deadline',
    'meta_start': r'reviewer[ +\-]+a ?c discussion and meta.reviewing begins',
    'meta': r'reviewer[ +\-]+a ?c discussion and meta.reviewing ends',
    'reviewer_discussion_end': r'reviewer[ +\-]+ac discussion period ends|ac[ \-]+reviewer discussion ends',
    'notification': r'final decisions|author notification(?: \(final decisions\))?|paper author notifications',
    'camera': r'(?:paper )?camera[ \-]?ready(?: submission)? deadline',
}
SOURCES = {
    'iclr27': ('https://iclr.cc/Conferences/2027/Dates', 'Paper Submissions'),
    'icml27': ('https://icml.cc/Conferences/2027/Dates', 'Paper Submissions'),
    'icml26': ('https://icml.cc/Conferences/2026/Dates', 'Paper Submissions'),
    'neurips26': ('https://nips.cc/Conferences/2026/Dates', 'Main Conference Paper Submission'),
    'cvpr27': ('https://cvpr.thecvf.com/Conferences/2027/Dates', 'Paper Submissions'),
    'aistats27': ('https://virtual.aistats.org/Conferences/2027/Dates', 'Paper Submissions'),
}

class Rows(HTMLParser):
    def __init__(self):
        super().__init__(); self.rows=[]; self.cells=None; self.cell=None; self.deleted=0
    def handle_starttag(self, tag, attrs):
        if tag in ('del','s','strike'): self.deleted+=1
        if tag=='tr': self.cells=[]
        if tag in ('td','th') and self.cells is not None: self.cell=[]
    def handle_data(self, data):
        if self.cell is not None and not self.deleted: self.cell.append(data)
    def handle_endtag(self, tag):
        if tag in ('del','s','strike'): self.deleted=max(0,self.deleted-1)
        if tag in ('td','th') and self.cell is not None:
            self.cells.append(re.sub(r'\s+', ' ', ' '.join(self.cell)).strip()); self.cell=None
        if tag=='tr' and self.cells is not None:
            if self.cells: self.rows.append(self.cells)
            self.cells=None

MONTHS={m.lower(): i+1 for i,m in enumerate(['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'])}
def parse_date(text):
    """Parse one explicit month/day/year; ambiguous ranges and missing zones stay dates."""
    if re.search(r'\b\d{1,2}(?:st|nd|rd|th)?\s*(?:-|–|through|to)\s*(?:[A-Za-z]|\d)',text,re.I): return None
    text=re.sub(r'\b(\d{1,2})\s+([A-Za-z]{3})[a-z]*\s+(20\d{2})\b',r'\2 \1 \3',text)
    matches=list(re.finditer(r'\b([A-Za-z]{3})[a-z]*\s+(\d{1,2})(?:st|nd|rd|th)?[,\s]+[\u2019\x27]?(\d{2}|\d{4})\b', text))
    if len(matches)!=1: return None
    m=matches[0]; month=MONTHS.get(m[1].lower())
    if not month: return None
    year=int(m[3]); year=year+2000 if year<100 else year
    try: value=date(year,month,int(m[2])).isoformat()
    except ValueError: return None
    if re.search(r'(?:Anywhere on Earth|\bAoE\b)',text,re.I):
        return {'at':value+'T23:59:00-12:00','original':value+' 23:59 AoE'}
    # A bare date is never interpreted as a known time of day.
    return {'on':value,'original':value+' · 시각 미공개'}

def date_value(record):
    return record.get('at') or record.get('on') or record.get('date')

def apply_update(c,stage,value,source,evidence,now,changes):
    records=c.setdefault('milestones',{}); previous=records.get(stage,{})
    before=date_value(previous); after=date_value(value)
    keep={k:previous[k] for k in ('previous','change_kind','changed_at') if k in previous}
    def comparable(raw):
        return datetime.fromisoformat(raw.replace('Z','+00:00')) if 'T' in raw else date.fromisoformat(raw)
    changed=bool(before and after and before[:10]!=after[:10])
    if before and after and 'T' in before and 'T' in after:
        changed=comparable(before)!=comparable(after)
    if changed:
        later=comparable(after)>comparable(before) if ('T' in before)==('T' in after) else after[:10]>before[:10]
        kind='extended' if later else 'advanced'
        keep={'previous':before,'change_kind':kind,'changed_at':now}
        changes.append({'conference_id':c['id'],'stage':stage,'from':before,'to':after,'kind':kind,'detected_at':now,'source':source,'evidence':evidence})
    elif not before and after:
        changes.append({'conference_id':c['id'],'stage':stage,'from':None,'to':after,'kind':'published','detected_at':now,'source':source,'evidence':evidence})
    records[stage]={**value,**keep,'source':source,'checked':now[:10],'evidence':evidence,'auto':True}
    matching=[e for e in c['events'] if e['stage']==stage]
    if len(matching)==1:
        e=matching[0]
        if 'at' in value:
            for k in ('date','end','on','dateOnly'): e.pop(k,None)
            e.update(value);e['source']=source
        elif 'on' in value:
            for k in ('at','on'): e.pop(k,None)
            e.update(date=value['on'],end=value['on'],dateOnly=True,original=value.get('original',value['on']),source=source)
        elif 'date' in value:
            for k in ('at','on','dateOnly'):e.pop(k,None)
            e.update(value);e['source']=source

def infer_stage(e):
    label=e['label']
    if e['type']=='conference': return 'conference'
    if '커밋' in label: return 'commitment'
    if '초록' in label or '등록 마감' in label: return 'abstract'
    if '본논문' in label or '논문 마감' in label: return 'paper'
    return e.get('stage','paper')

def fetch(url):
    for attempt in range(3):
        try:
            with urlopen(Request(url,headers={'User-Agent':'PaperSeason-ScheduleMonitor/1.0 (+public conference dates)'}),timeout=25) as r:
                return r.read(3_000_000),r.headers.get('Content-Type','')
        except OSError as exc:
            if isinstance(exc,HTTPError) and exc.code not in (429,500,502,503,504):raise
            if attempt==2:raise
            time.sleep(attempt+1)

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--offline',action='store_true'); ap.add_argument('--only'); args=ap.parse_args()
    data=json.loads((ROOT/'data/conferences.json').read_text(encoding='utf-8'))
    now=datetime.now(timezone.utc).isoformat(timespec='seconds'); report=[]
    previous_path=ROOT/'data/sync-status.json'
    previous=json.loads(previous_path.read_text(encoding='utf-8')) if previous_path.exists() else {}
    changes_path=ROOT/'data/changes.json'
    changes=json.loads(changes_path.read_text(encoding='utf-8')) if changes_path.exists() else []
    old={r['id']:r for r in previous.get('sources',[])}
    target=set(args.only.split(',')) if args.only else None
    for c in data:
        for e in c['events']: e.setdefault('stage',infer_stage(e))
        records=c.setdefault('milestones',{})
        for e in c['events']:
            if e.get('at') or e.get('date'):
                records.setdefault(e['stage'],{k:e[k] for k in ('at','date','end','zone','original','source','note') if k in e})
                records[e['stage']].setdefault('source',c['source'])
                records[e['stage']].setdefault('checked','2026-12-03')
        if args.offline or (target and c['id'] not in target): continue
        url,section=SOURCES.get(c['id'],(WORKSHOPS[c['id']]['pages'][0] if c['id'] in WORKSHOPS else CUSTOM_SOURCES.get(c['id'],c['source']),None))
        automatic=bool(section or c['id'] in CUSTOM_SOURCES or c['id'] in WORKSHOPS)
        entry={'id':c['id'],'source':url,'checked_at':now,'mode':'automatic' if automatic else 'monitor'}
        try:
            content,kind=fetch(url)
            stable=content
            if 'html' in kind:
                visible=re.sub(r'<(script|style)\b[^>]*>.*?</\1>','',content.decode('utf-8',errors='replace'),flags=re.I|re.S)
                stable=re.sub(r'\s+',' ',unescape(re.sub(r'<[^>]+>',' ',visible))).strip().encode('utf-8')
            fingerprint=hashlib.sha256(stable).hexdigest()
            entry['fingerprint']=fingerprint
            entry['changed']=bool(old.get(c['id'],{}).get('fingerprint') and old[c['id']]['fingerprint']!=fingerprint)
            if c['id'] in WORKSHOPS:
                updates=extract_workshop(c['id'],content.decode('utf-8',errors='replace'),url,parse_date)
                for extra_url in WORKSHOPS[c['id']]['pages'][1:]:
                    extra,_=fetch(extra_url)
                    updates+=extract_workshop(c['id'],extra.decode('utf-8',errors='replace'),extra_url,parse_date)
                if not updates:raise ValueError('Workshop schedule not found; last verified dates retained')
                for stage,value,source,evidence in updates:apply_update(c,stage,value,source,evidence,now,changes)
                collected={x[0] for x in updates}
                expected=set(WORKSHOPS[c['id']]['rules'])|{'conference'}
                missing=sorted(expected-collected)
                for stage in missing:
                    if stage in records:records[stage]['needs_review']=True
                entry.update(status='needs-review' if missing else 'synced',updated_fields=len(updates),review_fields=missing)
            elif c['id'] in CUSTOM_SOURCES:
                updates=extract_custom(c['id'],content.decode('utf-8',errors='replace'),parse_date)
                if not updates: raise ValueError('Published-date structure changed; last verified values retained')
                for stage,value,evidence in updates:apply_update(c,stage,value,url,evidence,now,changes)
                collected={stage for stage,value,evidence in updates}
                missing=[stage for stage,r in records.items() if r.get('auto') and stage not in collected]
                for stage in missing:records[stage]['needs_review']=True
                entry.update(status='needs-review' if missing else 'synced',updated_fields=len(updates),review_fields=missing)
            elif not section:
                entry['status']='changed-review' if entry['changed'] or old.get(c['id'],{}).get('status')=='changed-review' else 'monitored'
                entry['message']='공식 페이지 변경 감시 · 날짜 자동 추출 규칙은 아직 미지원'
            else:
                html=content.decode('utf-8',errors='replace')
                # Restrict extraction to one named main-track table; no workshop matches.
                start=re.search(r'>\s*'+re.escape(section)+r'\s*<',html,re.I)
                if not start: raise ValueError('Main-track section not found')
                end=html.find('</table>',start.end())
                if end<0: raise ValueError('Main-track table not found')
                parser=Rows(); parser.feed(html[start.end():end+8])
                rows=[]
                for raw in parser.rows:
                    row=list(raw)
                    while row and not row[0]: row.pop(0)
                    if len(row)==1 and rows: break
                    if len(row)>=2: rows.append(row)
                found=0; missing=[]
                for stage,pattern in RULES.items():
                    candidates=[(row[1],row[0]) for row in rows if re.fullmatch(pattern,re.sub(r'\s+',' ',row[0]).strip(),re.I)]
                    parsed=[(parse_date(value),label,value) for value,label in candidates]
                    parsed=[x for x in parsed if x[0]]
                    unique={json.dumps(x[0],sort_keys=True) for x in parsed}
                    if len(unique)!=1:
                        if stage in records and records[stage].get('auto'): records[stage]['needs_review']=True; missing.append(stage)
                        continue
                    value,label,evidence=parsed[0]
                    if stage in {'reviews','discussion_start','discussion_end','meta_start','meta','reviewer_discussion_end','notification','desk'} and 'at' in value:
                        value={'on':value['at'][:10],'original':value['original']+' · 시각 미공개'}
                    if abs(int((value.get('at') or value['on'])[:4])-c['year'])>1: continue
                    apply_update(c,stage,value,url,label+' | '+evidence,now,changes)
                    found+=1
                    # Update pre-existing exact-time deadlines too. Bare dates do not replace known times.
                if not found: raise ValueError('No supported date rows; preserved prior values')
                entry.update(status='needs-review' if missing else 'synced',updated_fields=found,review_fields=missing)
        except Exception as exc:
            entry.update(status='error',message=str(exc)[:180])
        report.append(entry)
    registry=[{'id':s,'label':label,'group':group} for s,label,group in STAGES]
    (ROOT/'data/stages.json').write_text(json.dumps(registry,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (ROOT/'data/conferences.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (ROOT/'data/changes.json').write_text(json.dumps(changes[-250:],ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    if not args.offline:
        merged={**old,**{r['id']:r for r in report}}
        status={'last_run':now,'sources':list(merged.values())}
        previous_path.write_text(json.dumps(status,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    else: status=previous
    js='// Generated by scripts/sync_dates.py; edit data/conferences.json.\n'
    js+='window.CONFERENCES = '+json.dumps(data,ensure_ascii=False)+';\n'
    js+='window.STAGES = '+json.dumps(registry,ensure_ascii=False)+';\n'
    js+='window.SYNC_STATUS = '+json.dumps(status,ensure_ascii=False)+';\n'
    js+='window.DATE_CHANGES = '+json.dumps(changes[-250:],ensure_ascii=False)+';\n'
    (ROOT/'conferences.js').write_text(js,encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__': main()
