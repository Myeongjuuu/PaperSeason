"""Preserve an explicitly published clock; never infer a zone from the venue."""
from datetime import datetime, timedelta, timezone
import re
from zoneinfo import ZoneInfo

CLOCK=re.compile(r'\b(\d{1,2})(?:[:.](\d{2})\s*(a\.?m\.?|p\.?m\.?)?|\s*(a\.?m\.?|p\.?m\.?))\b',re.I)

def has_clock(text):
    return bool(CLOCK.search(text))

def with_clock(day,text):
    text=text.replace('−','-');clock=CLOCK.search(text)
    aoe=bool(re.search(r'\bAoE\b|Anywhere on Earth',text,re.I))
    if not clock:
        return {'at':day+'T23:59:00-12:00','original':day+' 23:59 AoE'} if aoe else {'on':day,'original':day+' · 시각 미공개'}
    h,m=int(clock[1]),int(clock[2] or 0);meridiem=(clock[3] or clock[4] or '').lower().replace('.','')
    if meridiem:
        if not 1<=h<=12:return None
        h=h%12+(12 if meridiem=='pm' else 0)
    if h>23 or m>59:return None
    offset=re.search(r'\b(?:UTC|GMT)\s*([+-])\s*(\d{1,2})(?::(\d{2}))?',text,re.I)
    fixed={'PST':-480,'PDT':-420,'EST':-300,'EDT':-240,'CET':60,'CEST':120,'KST':540,'UTC':0,'GMT':0}
    abbreviation=re.search(r'\b(PST|PDT|EST|EDT|CET|CEST|KST|UTC|GMT)\b',text,re.I)
    if offset:
        hours,minutes=int(offset[2]),int(offset[3] or 0)
        if hours>14 or minutes>59 or hours==14 and minutes:return None
        tz=timezone(timedelta(minutes=(hours*60+minutes)*(1 if offset[1]=='+' else -1)));label='UTC'+str(tz)[3:]
    elif aoe:tz=timezone(timedelta(hours=-12));label='AoE'
    elif abbreviation:
        label=abbreviation[1].upper();tz=timezone(timedelta(minutes=fixed[label]))
    else:
        named=re.search(r'\b(?:America|Asia|Europe|Pacific|Australia|Africa|Atlantic|Indian)/[\w+-]+(?:/[\w+-]+)?',text)
        if named:label=named[0]
        elif re.search(r'\bPacific Time\b|\bPT\b',text,re.I):label='America/Los_Angeles'
        else:return {'on':day,'local_time':f'{h:02d}:{m:02d}','original':f'{day} {h:02d}:{m:02d} · 시간대 미공개'}
        try:tz=ZoneInfo(label)
        except (KeyError,ValueError):return None
    at=datetime.fromisoformat(day).replace(hour=h,minute=m,tzinfo=tz).isoformat()
    return {'at':at,'original':f'{day} {h:02d}:{m:02d} {label}'}
