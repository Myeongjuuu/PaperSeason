"""Official-site adapters. Each configuration names a main-track source and scope."""
from html.parser import HTMLParser
import re
from datetime import datetime
from zoneinfo import ZoneInfo

CUSTOM_SOURCES={
 'interspeech27':'https://interspeech2027.org/calls/call_for_papers/',
 'icassp27':'https://2027.ieeeicassp.org/important-dates/',
 'icra27':'https://www.ieee-ras.org/conferences-workshops/fully-sponsored/icra/',
 'embc27':'https://embc.embs.org/2027/important-dates/',
 'isbi27':'https://biomedicalimaging.org/2027/',
 'miccai27':'https://miccai.org/2026/11/24/miccai-2027-auckland-new-zealand/',
}

class PublishedText(HTMLParser):
    """Exclude retired dates, scripts, and styles rather than choosing the last date."""
    def __init__(self): super().__init__();self.skip=0;self.parts=[]
    def handle_starttag(self,tag,attrs):
        if tag in ('del','s','strike','script','style'):self.skip+=1
        if tag in ('p','div','li','tr','td','h1','h2','h3','h4','h5','br'):self.parts.append(' ')
    def handle_endtag(self,tag):
        if tag in ('del','s','strike','script','style'):self.skip=max(0,self.skip-1)
        self.parts.append(' ')
    def handle_data(self,data):
        if not self.skip:self.parts.append(data)

DATE=r'(\d{1,2}\s+[A-Za-z]{3,9}\s+20\d{2})'
def extract_custom(cid,html,parse):
    family=re.sub(r'\d+$','',cid)
    p=PublishedText();p.feed(html);text=re.sub(r'\s+',' ',' '.join(p.parts)).strip()
    updates=[]
    def add(stage,pattern,zone=None,end_of_day=False):
        found=re.findall(pattern,text,re.I)
        values={m if isinstance(m,str) else m[0] for m in found}
        if len(values)!=1:return
        raw=next(iter(values));value=parse(raw)
        if not value:return
        if end_of_day:
            day=value.get('on') or value['at'][:10]
            if zone=='AoE':value={'at':day+'T23:59:00-12:00','original':day+' 23:59 AoE'}
            else:
                at=datetime.fromisoformat(day+'T23:59:00').replace(tzinfo=ZoneInfo(zone)).isoformat()
                value={'at':at,'original':day+' 23:59 '+zone}
        updates.append((stage,value,raw+' | '+stage))
    if family=='interspeech':
        add('paper',DATE+r'\s+Paper submission deadline')
        add('paper_update',DATE+r'\s+Paper update deadline')
        add('notification',DATE+r'\s+Paper acceptance notification')
        add('camera',DATE+r'\s+Camera.ready paper submission')
        period=re.search(r'\b(\d{1,2})[–-](\d{1,2})\s+([A-Za-z]+)\s+(20\d{2})\s+Rebuttal period',text,re.I)
        if period:
            for stage,n in [('rebuttal_start',1),('rebuttal_end',2)]:
                raw=f'{period[n]} {period[3]} {period[4]}';v=parse(raw)
                if v:updates.append((stage,v,period[0]))
    elif family=='icassp':
        for stage,label in [('paper','Full Paper Submission Deadline'),('notification','Paper Acceptance Notification'),('camera','Final Paper Submission'),('registration','Author Registration Deadline')]:
            add(stage,DATE+r'\s+(?:(?!\b\d{1,2}\s+[A-Za-z]+\s+20\d{2}).){0,120}?'+label)
    elif family=='embc':
        start=text.find('Full Contributed Papers');end=text.find('1 Page Research Poster Papers',start)
        text=text[start:end] if start>=0 and end>start else ''
        add('paper',DATE+r'\s+Submission Deadline','AoE',True)
        add('notification',DATE+r'\s+Accept/Reject Notification')
        add('camera',DATE+r'\s+Final Submission Deadline','AoE',True)
    elif family=='isbi':
        start=text.find('Four Page Papers');end=text.find('One Page Abstracts',start)
        main=text[start:end] if start>=0 and end>start else ''
        rest=text[end:text.find('Challenges',end)] if end>=0 else ''
        text=main
        add('paper',r'Four Page Papers\s+Submission\s+(?:Monday|Tuesday|Wednesday|Thursday|Friday)?\s*'+DATE,'America/New_York',True)
        add('notification',r'Notification\s+(?:Monday|Tuesday|Wednesday|Thursday|Friday)?\s*'+DATE)
        add('camera',r'Final Submission\s+(?:Monday|Tuesday|Wednesday|Thursday|Friday)?\s*'+DATE,'America/New_York',True)
        text=rest
        add('abstract',r'(?<!Final )Submission\s+(?:Monday|Tuesday|Wednesday|Thursday|Friday)?\s*'+DATE,'America/New_York',True)
    elif family=='icra':
        add('paper',r'Paper Submission Deadline\s+'+DATE,'America/Los_Angeles',True)
        add('notification',r'Notification of paper acceptance/rejection\s+'+DATE)
        add('camera',r'Submission of final papers\s+'+DATE,'America/Los_Angeles',True)
    elif family=='miccai':
        add('paper',r'MICCAI 20\d{2} Paper Submissions Due\s*[-–:]?\s*'+r'([A-Za-z]{3,9}\s+\d{1,2},?\s+20\d{2})')
        add('abstract',r'MICCAI 20\d{2} Abstract Deadline\s*[-–:]?\s*'+r'([A-Za-z]{3,9}\s+\d{1,2},?\s+20\d{2})')
    return updates
