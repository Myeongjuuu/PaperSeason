"""Conservative multi-page lifecycle extraction and edition discovery.

Only official pages linked by a registered source are followed. Conflicting,
unlabelled and yearless dates are reported, never guessed. ARR dates are joined
by the venue table's exact submission date, not by the conference year.
"""
from datetime import date, datetime, timedelta
from html.parser import HTMLParser
import re
from urllib.parse import urljoin, urlsplit, urlunsplit
from published_time import has_clock

ARR_URL = 'https://aclrollingreview.org/dates'
NLP = {'ACL', 'NAACL', 'EACL', 'EMNLP'}
ACTION_STAGES = {'profile', 'abstract', 'paper', 'paper_update', 'supplement',
                 'rebuttal_start', 'rebuttal_end', 'commitment', 'camera',
                 'registration', 'poster', 'slides', 'video', 'copyright',
                 'checklist', 'reviewer_registration', 'reviewer_profile', 'withdrawal',
                 'short_abstract', 'late_abstract', 'camera_early', 'coauthor_profile',
                 'early_registration', 'regular_registration'}

# Labels are deliberately anchored. Industry, demo, tutorial and workshop rows
# never match a main-conference deadline by substring.
LABELS = {
 'cfp': r'(?:main )?call for papers (?:published|released|opens|is out)',
 'profile': r'(?:all authors? )?(?:openreview )?(?:account|profile|orcid)(?: and orcid)? (?:creation |registration )?deadline',
 'abstract': r'(?:main |full |regular )?(?:paper )?(?:abstract|paper registration)(?: submission)?(?: deadline| due)?',
 'paper': r'(?:main |full |regular |research )?(?:paper |papers? )?(?:submission deadline|submissions? due)|(?:main |full |regular |research )?papers? deadline|main submission deadline(?: \(arr\))?|(?:final )?arr submission(?: date| deadline)?',
 'paper_update': r'(?:paper |final )?(?:update|revision)(?: submission)? deadline',
 'supplement': r'(?:supplementary|supplemental)(?: materials?)?(?: submission)?(?: deadline| due)?',
 'peer': r'(?:paper )?review(?:ing)? (?:begins|starts)',
 'peer_end': r'(?:paper )?reviews? (?:due|deadline)|review(?:ing)? deadline',
 'reviews': r'(?:initial |paper )?reviews? (?:released(?: to authors)?|available|release(?: date)?)',
 'rebuttal_start': r'(?:author )?(?:response|rebuttal)(?: period)? (?:begins|starts|opens)',
 'rebuttal_end': r'(?:author )?(?:response|rebuttal)s?(?: submission)? (?:deadline|due|ends|closes)',
 'discussion_start': r'(?:author[ +\-]+reviewer(?:[ +\-]+ac)? |author )?discussion(?: period)? (?:starts|begins)',
 'discussion_end': r'(?:author[ +\-]+reviewer(?:[ +\-]+ac)? |author )?discussion(?: period)? (?:ends|deadline)',
 'meta': r'meta[ -]?reviews? (?:release(?: date)?|released|available)',
 'meta_end': r'meta[ -]?review(?:ing|s)? (?:deadline|due|ends)',
 'commitment': r'(?:(?:naacl|acl|eacl|emnlp) )?(?:arr )?commitment(?: date| deadline| due)?',
 'notification': r'(?:main |paper )?(?:acceptance |author )?notification(?: of (?:paper )?acceptance(?:/rejection)?)?(?: \(main\)| date| deadline)?|notification of acceptance \(main\)|(?:final |paper )?(?:decisions?|acceptance notification)(?: released| announcement| date)?',
 'camera': r'(?:main |paper )?(?:camera[ -]?ready|final paper|final version)s?(?: papers?)?(?: submission)?(?: deadline| due|s? due)?(?: \(main\))?',
 'registration': r'(?:early |early-bird |presenting )?author registration(?: deadline| due)?',
 'early_registration': r'early[ -]?bird registration(?: deadline| due)?',
 'regular_registration': r'(?:regular|standard) registration(?: deadline| due)?',
 'poster': r'poster(?: submission| upload)?(?: deadline| due)',
 'slides': r'(?:presentation )?slides?(?: submission| upload)?(?: deadline| due)',
 'video': r'(?:presentation |pre-recorded )?video(?: submission| upload)?(?: deadline| due)',
 'copyright': r'(?:copyright|publication agreement)(?: form)?(?: submission)?(?: deadline| due)',
 'checklist': r'(?:responsible nlp |ethics )?checklist(?: submission)?(?: deadline| due)',
 'reviewer_registration': r'(?:reviewer|designated contributor|service contributor) registration(?: deadline)?',
 'reviewer_profile': r'reviewer registration deadline for all authors',
 'withdrawal': r'(?:paper )?withdrawal deadline',
 'conference': r'(?:main )?conference(?: dates?| days?)?|main conference(?: dates?)?',
 'proceedings': r'proceedings (?:published|publication|release)(?: date)?',
}
PERIODS = {
 'author response': ('rebuttal_start', 'rebuttal_end'),
 'author response period': ('rebuttal_start', 'rebuttal_end'),
 'rebuttal': ('rebuttal_start', 'rebuttal_end'),
 'rebuttal period': ('rebuttal_start', 'rebuttal_end'),
 'author discussion period': ('discussion_start', 'discussion_end'),
 'reviewer engagement and author-reviewer discussion': ('discussion_start', 'discussion_end'),
 'discussion period': ('discussion_start', 'discussion_end'),
 'reviewing period': ('peer', 'peer_end'),
}


class Page(HTMLParser):
    def __init__(self):
        super().__init__(); self.skip = 0; self.lines = []; self.buf = []
        self.rows = []; self.cells = None; self.cell = None
        self.links = []; self.anchor = None; self.anchor_text = []
        self.headings = []; self.heading = None; self.heading_text = []
    def flush(self):
        line = re.sub(r'\s+', ' ', ' '.join(self.buf)).strip()
        if line: self.lines.append(line)
        self.buf = []
    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style', 'del', 'strike', 's'): self.skip += 1
        if self.skip: return
        if tag in ('p', 'li', 'tr', 'div', 'h1', 'h2', 'h3', 'h4', 'br'): self.flush()
        if tag == 'tr': self.cells = []
        if tag in ('td', 'th') and self.cells is not None: self.cell = []
        if tag == 'a': self.anchor = dict(attrs).get('href'); self.anchor_text = []
        if tag in ('title', 'h1', 'h2'): self.heading = tag; self.heading_text = []
    def handle_data(self, data):
        if self.skip: return
        self.buf.append(data)
        if self.cell is not None: self.cell.append(data)
        if self.anchor is not None: self.anchor_text.append(data)
        if self.heading: self.heading_text.append(data)
    def handle_endtag(self, tag):
        if tag in ('script', 'style', 'del', 'strike', 's'):
            self.skip = max(0, self.skip - 1); return
        if self.skip: return
        if tag in ('td', 'th') and self.cell is not None:
            if self.cells is not None:self.cells.append(re.sub(r'\s+', ' ', ' '.join(self.cell)).strip())
            self.cell = None
        if tag == 'tr' and self.cells is not None:
            if self.cells: self.rows.append(self.cells)
            self.cells = None
        if tag == 'a' and self.anchor:
            self.links.append((' '.join(self.anchor_text), self.anchor)); self.anchor = None
        if tag == self.heading:
            self.headings.append(' '.join(self.heading_text)); self.heading = None
        if tag in ('p', 'li', 'tr', 'div', 'h1', 'h2', 'h3', 'h4'): self.flush()


def page(html):
    p = Page(); p.feed(html); p.flush(); return p


def normalize(label):
    label=re.sub('camera-ready manuscripts','camera-ready papers',label,flags=re.I)
    label = re.sub(r'\s*\(long\s*&\s*short(?: papers)?\)', '', label, flags=re.I)
    label = re.sub(r'\b(naacl|eacl|acl|emnlp) 20\d{2}\b', r'\1', label, flags=re.I)
    return re.sub(r'\s+', ' ', label.lower().replace('–', '-').replace('—', '-')).strip(' :*.')


def single(raw, parse, year=None, aoe=False):
    # Parentheses give an equivalent timezone, not a second deadline.
    if re.search(r'\bAoE\s*\(',raw,re.I):raw=re.split(r'\bAoE\s*\(',raw,maxsplit=1,flags=re.I)[0]+' AoE'
    raw=re.sub(r'([A-Za-z]+),\s+(20\d{2})',r'\1 \2',raw)
    raw = re.sub(r'(?<=\d)(?:st|nd|rd|th)\b', '', raw)
    raw = re.sub(r'(\d{1,2}),\s*(20\d{2})', r'\1 \2', raw)
    raw = re.sub(r'\*', '', raw)
    if year and not re.search(r'\b20\d{2}\b', raw): raw += f', {year}'
    iso = re.fullmatch(r'\s*(20\d{2}-\d\d-\d\d)\s*', raw)
    if iso:
        try: value = {'on': date.fromisoformat(iso[1]).isoformat(), 'original': iso[1]}
        except ValueError: return None
    else: value = parse(raw)
    if not value: return None
    # Parse an explicitly published clock and numeric UTC offset, including AoE.
    clock = re.search(r'\b(\d{1,2})[:.](\d\d)\s*(am|pm)?', raw, re.I)
    offset = re.search(r'UTC\s*([+-])\s*(\d{1,2})(?::(\d\d))?', raw, re.I)
    abbreviation=re.search(r'\b(PST|PDT|EST|EDT|CET|CEST)\b',raw)
    if clock and not offset and abbreviation:
        offsets={'PST':'-08:00','PDT':'-07:00','EST':'-05:00','EDT':'-04:00','CET':'+01:00','CEST':'+02:00'}
        h,m=int(clock[1]),int(clock[2])
        if clock[3]:h=h%12+(12 if clock[3].lower()=='pm' else 0)
        if h>23 or m>59:return None
        day=(value.get('at') or value.get('on'))[:10]
        return {'at':f'{day}T{h:02d}:{m:02d}:00{offsets[abbreviation[1]]}','original':f'{day} {h:02d}:{m:02d} {abbreviation[1]}'}
    if clock and (offset or aoe or re.search(r'\bAoE\b|Anywhere on Earth', raw, re.I)):
        h, m = int(clock[1]), int(clock[2])
        if clock[3]: h = h % 12 + (12 if clock[3].lower() == 'pm' else 0)
        if h > 23 or m > 59: return None
        z = f'{offset[1]}{int(offset[2]):02d}:{offset[3] or "00"}' if offset else '-12:00'
        if offset and int(offset[2]) > 14: return None
        day = (value.get('at') or value.get('on'))[:10]
        value = {'at': f'{day}T{h:02d}:{m:02d}:00{z}', 'original': f'{day} {h:02d}:{m:02d} UTC{z}'}
    elif aoe and 'on' in value:
        value = {'at': value['on'] + 'T23:59:00-12:00', 'original': value['on'] + ' 23:59 AoE'}
    return value


def period(raw, parse, year=None):
    """Explicit endpoints; only an ARR cycle supplies a missing year."""
    raw = raw.replace('–', '-').replace('—', '-').replace('~','-')
    raw = re.sub(r'\s+(?:AoE|Anywhere on Earth)\s*$', '', raw, flags=re.I)
    full=re.fullmatch(r'\s*([A-Za-z]+\s+\d{1,2},?\s+20\d{2})\s*(?:-|to)\s*([A-Za-z]+\s+\d{1,2},?\s+20\d{2})\s*',raw)
    if full:
        a,b=single(full[1],parse),single(full[2],parse)
        return (a,b) if a and b and a['on']<=b['on'] else None
    match = re.fullmatch(r'\s*([A-Za-z]+)\s+(\d{1,2})\s*(?:-|to)\s*(?:([A-Za-z]+)\s+)?(\d{1,2})(?:,?\s+(20\d{2}))?\*?\s*', raw)
    if not match:
        match2 = re.fullmatch(r'\s*(\d{1,2})\s*(?:-|to)\s*(\d{1,2})\s+([A-Za-z]+),?\s+(20\d{2})\s*', raw)
        if not match2: return None
        a = single(f'{match2[3]} {match2[1]}, {match2[4]}', parse)
        b = single(f'{match2[3]} {match2[2]}, {match2[4]}', parse)
    else:
        y = match[5] or year
        if not y: return None
        a = single(f'{match[1]} {match[2]}, {y}', parse)
        b = single(f'{match[3] or match[1]} {match[4]}, {y}', parse)
    if not a or not b or a['on'] > b['on']: return None
    return a, b


def extract(html, venue, url, parse):
    p = page(html); updates = []; issues = []
    # The global deadline timezone applies only when the publisher says ALL.
    text = ' '.join(p.lines)
    aoe = bool(re.search(r'all (?:paper )?(?:submission )?deadlines? (?:are|at|use|follow).{0,160}?(?:anywhere on earth|aoe|utc\s*[-−]\s*12)', text, re.I))
    rows = [list(r) for r in p.rows]
    for r in rows:
        while r and not r[0]: r.pop(0)
    pairs = [(r[0], ' '.join(r[1:])) for r in rows if len(r) >= 2 and r[0]]
    # Publishers also use a date-first table or a date followed by a heading.
    pairs += [(' '.join(r[1:]), r[0]) for r in rows if len(r)>=2 and single(r[0],parse)]
    # Also read individually labelled list/paragraph dates; table extraction wins.
    for line in p.lines:
        if len(line) > 350: continue
        m = re.fullmatch(r'(.+?)\s*:\s*(.+)', line)
        if m: pairs.append((m[1], m[2]))
        news=re.fullmatch(r'([A-Za-z]+\s+\d{1,2},\s+20\d{2})\s+((?:Main )?Call for papers is out)\.?',line,re.I)
        if news:pairs.append((news[2],news[1]))
    family,problems=extract_family(p,venue,url,parse)
    updates.extend(family);issues.extend(problems)
    if venue['name']=='BHI':return updates,issues
    for label, raw in pairs:
        clean = normalize(label)
        if re.search(r'\b(industry|demo|tutorial|workshop|special session|challenge)\b', clean) and venue.get('kind') != 'workshop': continue
        stage = next((s for s, pattern in LABELS.items() if re.fullmatch(pattern, clean, re.I)), None)
        if not stage and clean not in PERIODS: continue
        evidence = f'{label} | {raw}'
        if re.fullmatch(r'\s*(?:TBA|TBD|To be announced|To be determined|Coming soon|Not yet announced)\s*[.!]?\s*',raw,re.I):
            issues.append({'stage':stage or clean,'reason':'unannounced','source':url,'evidence':evidence});continue
        # Matching headings can introduce prose rather than a date.
        if not re.search(r'\b20\d{2}\b|\b\d{1,2}\s+[A-Za-z]+|\b[A-Za-z]+\s+\d{1,2}\b',raw):continue
        if clean in PERIODS or stage == 'conference':
            bounds = period(raw, parse)
            if bounds:
                a, b = bounds
                if stage == 'conference':
                    updates.append((stage, {'date': a['on'], 'end': b['on'], 'dateOnly': True}, url, evidence))
                else:
                    for key, value in zip(PERIODS[clean], bounds):
                        if (aoe or re.search(r'\bAoE\b', raw, re.I)) and key.endswith('_end'):
                            value = {'at': value['on']+'T23:59:00-12:00', 'original': value['on']+' 23:59 AoE'}
                        updates.append((key, value, url, evidence))
                continue
        value = single(raw, parse, aoe=aoe and stage in ACTION_STAGES and not stage.endswith('_start'))
        if not value: issues.append({'stage': stage or clean, 'reason': 'ambiguous-or-unpublished', 'source': url, 'evidence': evidence}); continue
        if abs(int((value.get('at') or value['on'])[:4]) - venue['year']) > 1: continue
        # Announcement dates remain dates unless a clock was actually published.
        if stage not in ACTION_STAGES and 'at' in value and not has_clock(raw):
            value = {'on': value['at'][:10], 'original': value['at'][:10] + ' · 시각 미공개'}
        updates.append((stage, value, url, evidence))
    return updates, issues


def extract_family(p, venue, url, parse):
    """Additional official layouts with explicit main-track/edition scope."""
    result=[];issues=[];name=venue['name'];lines=p.lines
    def add(stage,raw,aoe=False,year=None):
        value=single(raw,parse,year,aoe)
        if value and abs(int((value.get('at') or value['on'])[:4])-venue['year'])<=1:result.append((stage,value,url,f'{name} {venue["year"]} | {stage} | {raw}'))
    if name=='BHI' and 'Regular paper' in lines:
        start=lines.index('Regular paper');end=next((i for i in range(start+1,len(lines)) if lines[i].lower().startswith('1-page abstract')),len(lines))
        labels={'Round 1 submission deadline:':'paper','Round 1 reviews released:':'reviews','Round 2 author revisions/rebuttal deadline:':'rebuttal_end','Final paper acceptance notification:':'notification'}
        pst=bool(re.search(r'All deadlines are 11:59pm USA \(PST\)',' '.join(lines),re.I))
        for line in lines[start+1:end]:
            for label,stage in labels.items():
                if line.startswith(label):add(stage,line[len(label):].strip()+(' 23:59 PST' if pst and stage in ACTION_STAGES else ''))
    elif name=='BCI Meeting':
        bounds=next((b for h in p.headings if (b:=period(h,parse)) and int(b[0]['on'][:4])==venue['year']),None)
        if not bounds:
            return ([],[{'stage':'conference','reason':'edition-not-identified','source':url}]) if url.rstrip('/')==venue.get('source',url).rstrip('/') else ([],[])
        result.append(('conference',{'date':bounds[0]['on'],'end':bounds[1]['on']},url,' | '.join(x['on'] for x in bounds)))
        labels={'Call for abstracts (poster/oral presentation) opens':'cfp','Last day for posters/oral submission':'abstract','Notification abstracts (posters/oral presentation) acceptance':'notification','Last day to register at early-bird conference rate':'early_registration','Last day to register at regular conference rate':'regular_registration','Last day to register at final conference rate':'registration'}
        for row in p.rows:
            if len(row)==4 and row[3] in labels:add(labels[row[3]],f'{row[0]} {row[1]}, {row[2]}')
    elif name=='AAAI' and 'Main Conference Timetable for Authors' in lines:
        start=lines.index('Main Conference Timetable for Authors')
        end=next((i for i in range(start+1,len(lines)) if lines[i].startswith('Note: Deadlines are track-specific')),len(lines))
        rules={'Abstracts due':'abstract','Full papers due':'paper','Supplementary material and code due':'supplement',
               'Notification of Phase 1 rejections':'desk','Notification of final acceptance or rejection':'notification'}
        for i in range(start+1,end):
            for label,stage in rules.items():
                if lines[i].startswith(label) and i>start+1:add(stage,lines[i-1],stage in ACTION_STAGES)
            if lines[i]=='Author feedback window':
                bounds=period(lines[i-1],parse)
                if bounds:
                    for stage,value in zip(('rebuttal_start','rebuttal_end'),bounds):result.append((stage,value,url,lines[i-1]+' | Author feedback window'))
            if 'Submission of camera-ready files' in lines[i]:add('camera',lines[i].split('Submission of')[0],True)
    elif name=='COSYNE':
        for line in lines:
            if line.startswith('Presenter Registration Deadline:'):add('registration',line.split(':',1)[1])
            m=re.search(r'Authors notified of review outcome[^:]*:\s*([A-Za-z]+)\s+(20\d{2})',line,re.I)
            if m:
                try:month=datetime.strptime(m[1],'%B').month
                except ValueError:continue
                result.append(('notification',{'month':f'{m[2]}-{month:02d}','original':m[1]+' '+m[2]},url,line))
    elif name=='OHBM':
        months={m:i+1 for i,m in enumerate(['January','February','March','April','May','June','July','August','September','October','November','December'])}
        for line in lines:
            m=re.match(r'([A-Za-z]+) (20\d{2}):\s*Accept/reject notifications',line,re.I)
            if m and m[1].title() in months:
                result.append(('notification',{'month':f'{m[2]}-{months[m[1].title()]:02d}','original':m[1]+' '+m[2]},url,line))
    elif name in {'EMBC','IROS'}:
        # Some next-edition sites publish only the meeting dates in a banner.
        for line in lines:
            raw=re.sub(r'^[^A-Za-z0-9]+','',line).strip()
            bounds=period(raw,parse)
            if bounds and bounds[0]['on'][:4]==str(venue['year']):
                result.append(('conference',{'date':bounds[0]['on'],'end':bounds[1]['on']},url,line));break
    elif name=='CCN' and 'dates-and-deadlines' in url:
        # CCN has independent 8-page and 2-page tracks; never overwrite one
        # abstract deadline with the other.
        for row in p.rows:
            if len(row)<2:continue
            raw,label=row[0],row[1]
            for needle,stage in [('8-page Proceedings Submission Deadline for Abstracts','abstract'),('8-page Proceedings Submission Deadline for Full Papers','paper'),('2-page Extended Abstracts Submissions Deadline','short_abstract'),('8-page Proceedings Notifications','notification')]:
                if label.startswith(needle):add(stage,raw)
    elif name=='SfN' and f'Neuroscience {venue["year"]}' in lines:
        for i,line in enumerate(lines):
            if i==0:continue
            if line=='Deadline for abstract submission, 5 p.m. EDT':
                value=single(lines[i-1],parse,venue['year'])
                if value:result.append(('abstract',{'at':value['on']+'T17:00:00-04:00','original':value['on']+' 17:00 EDT'},url,lines[i-1]+' | '+line))
            if line=='Edits to submitted abstracts must be entered by 2 p.m. EDT':
                value=single(lines[i-1],parse,venue['year'])
                if value:result.append(('paper_update',{'at':value['on']+'T14:00:00-04:00','original':value['on']+' 14:00 EDT'},url,lines[i-1]+' | '+line))
            if line=='Late-breaking abstract submission closes':add('late_abstract',lines[i-1],year=venue['year'])
    elif name=='MICCAI' and 'IMPORTANT-DATES' in url.upper() and 'MAIN CONFERENCE' in lines:
        start=lines.index('MAIN CONFERENCE');end=lines.index('SATELLITE EVENTS') if 'SATELLITE EVENTS' in lines else len(lines)
        labels={'Paper Abstract Registration (Intention to Submit)':['abstract'],
                'Main Conference Paper Submission (Including Supplementary Material)':['paper','supplement'],
                'Early Acceptance Notification; Reviews released to Authors':['notification_early','reviews'],
                'Notification of Paper Decisions':['notification'],
                'Camera-ready Submission for Early Accepted Papers':['camera_early'],
                'Camera-ready submission for All Other Papers':['camera'],
                'Author Conference Registration Deadline':['registration']}
        recent=None
        for line in lines[start+1:end]:
            if re.search(r'\b[A-Za-z]+\s+\d{1,2},?\s+20\d{2}\b',line) and not line.startswith('No Earlier'):
                recent=line
            if line in labels and recent:
                for stage in labels[line]:add(stage,recent)
            if line=='Rebuttal Period':
                # This official page currently prints a 2026 range within a
                # 2027 schedule. Preserve the evidence instead of fixing it.
                issues.append({'stage':'rebuttal_end','reason':'ambiguous-or-unpublished','source':url,'evidence':recent+' | '+line if recent else line})
    return result,issues


def official_links(html, source, year, limit=6, venue_name=None):
    root = urlsplit(source); choices = []
    for label, href in page(html).links:
        url = urljoin(source, href); parts = urlsplit(url)
        edition_link=bool(venue_name and re.fullmatch(re.escape(venue_name.rstrip('*'))+r'\s+'+str(year),label.strip(),re.I))
        same_host=(parts.hostname or '').removeprefix('www.')==(root.hostname or '').removeprefix('www.')
        if parts.scheme != 'https' or (not same_host and not edition_link) or '@' in url: continue
        abstract_pdf=venue_name=='OHBM' and re.search(r'OHBM_'+str(year)+r'_Abstract_Submission_(?:Guidelines|Instructions)',parts.path,re.I)
        if re.search(r'\.(?:pdf|png|jpe?g|ics|zip)$', parts.path, re.I) and not abstract_pdf: continue
        if any(int(y) != year for y in re.findall(r'\b20\d{2}\b', parts.netloc + parts.path)): continue
        if re.search(r'industry|demo|tutorial|workshop|challenge|special.session|affinity|competition|social|educational|ai4science|ai-and-health|ai-arts|social-good|journal.track|travel.award|community.event|call-for-gacs', label + ' ' + parts.path, re.I): continue
        if not edition_link and not re.search(r'important.?dates|deadlines?|call.?for.?papers|call.?for.?content|main_conference_papers|/calls/papers|(?:^|/)cfp(?:[./]|$)|author|submission|review.?process', label + ' ' + parts.path, re.I): continue
        url = urlunsplit((parts.scheme, parts.netloc, parts.path, parts.query, ''))
        if url != source and url not in choices: choices.append(url)
    choices.sort(key=lambda u:0 if re.search(r'important.?dates|/dates',u,re.I) else 1 if re.search(r'call.?for.?papers|/calls/',u,re.I) else 2 if re.search(r'review.?process',u,re.I) else 3)
    return choices[:limit]


def extract_arr(html, venue, parse):
    """Join a participating venue to exactly one ARR cycle by submission date."""
    p = page(html); updates = []; matched = None; cycles = []
    for row in p.rows:
        if len(row) >= 3 and re.sub(r'\s+',' ',row[0]).strip().lower() == f"{venue['name'].lower()} {venue['year']}":
            submission = single(row[1], parse); commit = single(row[2], parse)
            if submission and commit: matched = (submission, commit)
        if len(row) >= 7 and re.fullmatch(r'[A-Za-z]+ 20\d{2}', row[0]): cycles.append(row)
    if not matched: return [], [{'stage': 'arr', 'reason': 'venue-not-listed', 'source': ARR_URL}]
    submission, commitment = matched
    for stage, value in [('paper', submission), ('commitment', commitment)]:
        # ARR's dates page lists dates, not a clock; the venue CFP may add time.
        updates.append((stage, value, ARR_URL, f"{venue['name']} {venue['year']} | {stage} | {value['on']}"))
    found = False
    for row in cycles:
        year = int(row[0][-4:]); start = single(row[1], parse, year)
        if not start or start['on'] != submission['on']: continue
        found = True
        for stage, cell in [('reviewer_registration', row[2]), ('peer_end', row[3]), ('meta', row[5]), ('cycle_end', row[6])]:
            value = single(cell, parse, year)
            if value: updates.append((stage, value, ARR_URL, f'ARR {row[0]} | {stage} | {cell}'))
        bounds = period(row[4], parse, year)
        if bounds:
            for stage, value in zip(('rebuttal_start', 'rebuttal_end'), bounds): updates.append((stage, value, ARR_URL, f'ARR {row[0]} | Author Response | {row[4]}'))
        # Relative dates are used only when the exact rule is publicly explicit.
        text = ' '.join(p.lines)
        for stage, delta, pattern in [
            ('checklist', 2, r'checklist.{0,100}48h after submission'),
            ('coauthor_profile', 7, r'all authors.{0,500}one week after submission deadline')]:
            rule = re.search(pattern, text, re.I)
            if rule and (stage != 'coauthor_profile' or submission['on'] >= '2026-10-01'):
                day = (date.fromisoformat(submission['on']) + timedelta(days=delta)).isoformat()
                updates.append((stage, {'on': day, 'original': day + ' · 시각 미공개', 'derived_rule': rule[0]}, ARR_URL, f'ARR {row[0]} | {rule[0]}'))
        rule=re.search(r'at least the submitting author must have a functional profile by the submission deadline',text,re.I)
        if rule:updates.append(('profile',submission.copy(),ARR_URL,f'ARR {row[0]} | {rule[0]}'))
    return updates, [] if found else [{'stage': 'arr', 'reason': 'cycle-not-listed', 'source': ARR_URL}]


def reconcile(updates):
    """Do not choose silently between disagreeing official sources."""
    groups = {}; chosen = []; conflicts = []
    for item in updates: groups.setdefault(item[0], []).append(item)
    for stage, items in groups.items():
        precise=[x for x in items if x[1].get('at') or x[1].get('on') or x[1].get('date')]
        if precise and all(not x[1].get('month') or any((y[1].get('at') or y[1].get('on') or y[1].get('date'))[:7]==x[1]['month'] for y in precise) for x in items):items=precise
        days = {(v.get('at') or v.get('on') or v.get('date') or v.get('month'))[:10] for _, v, _, _ in items}
        exact = {datetime.fromisoformat(v['at']) for _, v, _, _ in items if v.get('at')}
        ends = {v.get('end') for _, v, _, _ in items if v.get('end')}
        if len(days) > 1 or len(exact) > 1 or len(ends) > 1:
            conflicts.append({'stage': stage, 'reason': 'conflicting-official-dates', 'sources': sorted({x[2] for x in items}), 'candidates': [{'source': u, 'date': v.get('at') or v.get('on') or v.get('date') or v.get('month')} for _,v,u,_ in items]})
            # ARR owns its review-cycle schedule. Keep the discrepancy visible,
            # while showing the current ARR date rather than dropping the event.
            arr = [x for x in items if x[2] == ARR_URL and stage in {'reviewer_registration','peer_end','meta','cycle_end','rebuttal_start','rebuttal_end','checklist','profile'}]
            if arr: chosen.append(arr[0])
            continue
        chosen.append(next((x for x in items if x[1].get('at')), items[0]))
    return chosen, conflicts


def edition_identity(html, name, year, source=None):
    name={'Winter BCI':'BCI'}.get(name,name)
    p=page(html);headings = ' '.join(p.headings)
    identity=r'\b'+re.escape(name.rstrip('*'))+r'\b'
    if any(re.search(identity,h,re.I) and re.search(r'\b'+str(year)+r'\b',h) for h in p.headings):return True
    # Shared conference platforms title Dates pages with only the year.
    aliases={'NeurIPS':{'nips.cc','neurips.cc'},'ICLR':{'iclr.cc'},'ICML':{'icml.cc'},'CVPR':{'cvpr.thecvf.com'},'ICCV':{'iccv.thecvf.com'},'ECCV':{'eccv.ecva.net'},'AISTATS':{'virtual.aistats.org'}}
    if source and urlsplit(source).hostname in aliases.get(name,set()) and p.headings and re.fullmatch(str(year)+r' Dates and Deadlines',p.headings[0].strip(),re.I):return True
    if re.search(r'\b20\d{2}\b',headings):return False
    # A stable official homepage may put the edition in its welcome banner.
    return bool(re.search(r'\b'+re.escape(name.rstrip('*'))+r'\s+'+str(year)+r'\b',' '.join(p.lines[:15]),re.I))


def wrong_edition(html, name, year):
    name={'Winter BCI':'BCI'}.get(name,name)
    headings = ' '.join(page(html).headings)
    pattern = r'\b' + re.escape(name.rstrip('*')) + r'\s*[- ]?\s*(20\d{2})\b'
    years = {int(y) for y in re.findall(pattern, headings, re.I)}
    return bool(years and year not in years)


def discover(data, fetch, now):
    """Validate official edition identities; preserve old editions unchanged.

    Network probes run in a bounded pool so unavailable future sites cannot
    prevent checks for all other venues. Results are committed in stable order.
    """
    from concurrent.futures import ThreadPoolExecutor
    latest = {}
    for c in data:
        if c.get('kind') != 'workshop' and (c['name'] not in latest or c['year'] > latest[c['name']]['year']):
            latest[c['name']] = c
    existing = {(c['name'], c['year']) for c in data}
    jobs = [(name,c,year) for name,c in latest.items()
            for year in sorted({now.year,now.year+1,c['year']+1})
            if c['year']<year<=now.year+2 and (name,year) not in existing]

    def probe(job):
        name,c,year=job;url=c['source'];candidates=[]
        try:
            raw,_=fetch(url)
            for label,href in page(raw.decode('utf-8',errors='replace')).links:
                linked=urljoin(url,href)
                if urlsplit(linked).scheme=='https' and str(year) in linked and re.search(re.escape(name.rstrip('*')),label+' '+linked,re.I):
                    candidates.append(linked)
        except Exception:
            pass
        for known in sorted((x for x in data if x['name']==name),key=lambda x:x['year'],reverse=True):
            if str(known['year']) in known['source']:
                candidates.append(known['source'].replace(str(known['year']),str(year)))
        if not candidates and not re.search('future.?meetings',url,re.I):
            candidates.append(url)
        entry={'name':name,'year':year,'source':candidates[0] if candidates else url}
        errors=[]
        for candidate in list(dict.fromkeys(candidates))[:4]:
            try:
                content,_=fetch(candidate)
                if not edition_identity(content.decode('utf-8',errors='replace'),name,year,candidate):
                    errors.append('Official page does not identify this edition');continue
                new={k:c[k] for k in ('name','field','fullName','tags') if k in c}
                cid=re.sub(r'\d+$','',c['id'])+str(year)[-2:]
                new.update(id=cid,year=year,location='개최지 확인 대기',source=candidate,kind='conference',events=[],milestones={},discovered_at=now.isoformat(timespec='seconds'))
                entry.update(source=candidate,status='discovered')
                return entry,new
            except Exception as exc:
                errors.append(str(exc)[:120])
        entry.update(status='unconfirmed',message='; '.join(errors)[:180] or 'No confirmed edition link or year URL pattern')
        return entry,None

    with ThreadPoolExecutor(max_workers=6) as pool:
        results=list(pool.map(probe,jobs))
    report=[]
    for entry,new in results:
        if new:
            if any(x['id']==new['id'] for x in data):
                entry.update(status='needs-review',message='Edition identifier collision')
            else:
                data.append(new)
        report.append(entry)
    return report
