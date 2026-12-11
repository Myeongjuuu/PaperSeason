from published_time import has_clock
"""Explicit, edition-scoped workshop sources; never use the parent suggested deadline."""
import re
from html.parser import HTMLParser
from official_adapters import PublishedText

WORKSHOPS={
 'ccai26':{'pages':['https://www.climatechange.ai/events/neurips2026'],'rules':{'abstract':r'Abstract submission deadline','paper':r'Submission deadline for workshop contributions','notification':r'Decisions released','conference':r'Workshop date'},'completed_strikes':True},
 'opt26':{'pages':['https://opt-ml.org/index.html'],'rules':{'paper':r'Deadline for submission of papers','notification':r'Notification of acceptance','camera':r'Camera.ready papers upload to openreview','conference':r'Workshop date'}},
 'robotlearning26':{'pages':['https://www.robot-learning.ml/2026/submissions/'],'rules':{'paper':r'Submission Deadline','notification':r'Decisions Announced','camera':r'Camera Ready Deadline','conference':r'Workshop Day'}},
 'brainbody26':{'pages':['https://brainbodyfm-workshop.github.io/call-for-papers.html'],'rules':{'paper':r'Submission Deadline','notification':r'Accept/Reject Notification','camera':r'Camera Ready Deadline','conference':r'Workshop'}},
 'ai4mat26':{'pages':['https://sites.google.com/view/ai4mat/submissions','https://sites.google.com/view/ai4mat/schedule'],'rules':{'paper':r'Submission Deadline','notification':r'Author Notification Deadline'}},
}
class Items(HTMLParser):
 def __init__(self):super().__init__();self.depth=0;self.parts=[];self.rows=[]
 def handle_starttag(self,tag,attrs):
  if tag=='li':
   if self.depth==0:self.parts=[]
   self.depth+=1
 def handle_endtag(self,tag):
  if tag=='li' and self.depth:
   self.depth-=1
   if not self.depth:self.rows.append(re.sub(r'\s+',' ',' '.join(self.parts)).strip())
 def handle_data(self,data):
  if self.depth:self.parts.append(data)

DATE=r'[A-Za-z]{3,9}\s+\d{1,2}(?:st|nd|rd|th)?\s*,\s*20\d{2}'
def extract_workshop(cid,html,url,parse):
 config=WORKSHOPS[cid]
 # A completely struck-through completed list is not a superseded date. CCAI
 # marks all closed milestones that way; retain the explicit "extended to" date.
 text_html=re.sub(r'</?(?:del|s|strike)\b[^>]*>','',html,flags=re.I) if config.get('completed_strikes') else html
 if not config.get('completed_strikes'):
  text_html=re.sub(r'<(del|s|strike)\b[^>]*>.*?</\1>','',text_html,flags=re.I|re.S)
 text_html=re.sub(r'202\s+6','2026',text_html)
 p=Items();p.feed(text_html);out=[]
 for stage,label in config['rules'].items():
  candidates=[]
  for row in p.rows:
   row=re.sub(r'202\s+6','2026',row)
   m=re.match(label+r'\s*:?[\s–-]*(.*)',row,re.I)
   if not m:continue
   raw=m[1]
   if re.search(r'extended to',raw,re.I):raw=re.split(r'extended to',raw,flags=re.I)[-1]
   dates=re.findall(DATE,raw)
   if len(dates)!=1:continue
   value=parse(dates[0]+(' AoE' if re.search(r'\bAoE\b',raw,re.I) else ''))
   if not value:continue
   if stage=='notification' and 'at' in value and not has_clock(raw):value={'on':value['at'][:10],'original':value['at'][:10]+' · time not announced'}
   if stage=='conference':
    day=(value.get('on') or value['at'][:10]);value={'date':day,'end':day,'zone':'Australia/Sydney'}
   candidates.append((stage,value,url,row))
  unique={str(x[1]) for x in candidates}
  if len(unique)==1:out.append(candidates[0])
 if cid=='ai4mat26' and url.endswith('/schedule'):
  p=PublishedText();p.feed(html);text=re.sub(r'\s+',' ',' '.join(p.parts))
  m=re.search(r'workshop is scheduled to be on (?:Saturday, )?('+DATE+')',text,re.I)
  if m:
   value=parse(m[1])
   if value:
    day=value.get('on') or value['at'][:10];out.append(('conference',{'date':day,'end':day,'zone':'Australia/Sydney'},url,m[0]))
 # Reject accidental rollover of mutable root sites to another edition.
 return [x for x in out if (x[1].get('at') or x[1].get('on') or x[1].get('date',''))[:4]=='2026']
