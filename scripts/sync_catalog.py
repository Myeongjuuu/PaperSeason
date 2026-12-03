"""Refresh edition-specific official workshop directories, independent of deadline adapters."""
import json,re,hashlib
from pathlib import Path
from datetime import datetime,timezone
from html import unescape
from urllib.parse import urljoin
from sync_dates import fetch
ROOT=Path(__file__).resolve().parents[1]
SOURCES=[
 {'parent':'NeurIPS','year':2026,'parser':'neurips','source':'https://blog.neurips.cc/2026/08/10/announcing-the-neurips-2026-workshops/'},
 {'parent':'ICLR','year':2026,'parser':'iclr','source':'https://blog.iclr.cc/2026/01/13/iclr2026-workshops/'},
 {'parent':'ICML','year':2026,'parser':'icml','source':'https://blog.icml.cc/2026/04/06/announcing-the-icml-2026-workshops-and-affinity-workshops/'},
 {'parent':'CVPR','year':2026,'parser':'cvpr','source':'https://cvpr.thecvf.com/Conferences/2026/Workshops'},
 {'parent':'ACL','year':2026,'parser':'acl','source':'https://2026.aclweb.org/program/workshops/'},
 {'parent':'EACL','year':2027,'parser':'eacl','source':'https://2027.eacl.org/program/workshops/'},
]
def plain(s):return re.sub(r'\s+',' ',unescape(re.sub('<[^>]+>',' ',s))).strip()
def anchors(s):return [(plain(t),unescape(u)) for u,t in re.findall(r'<a\b[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>',s,re.I|re.S)]
def extract(config,html):
 mode=config['parser'];items=[]
 if mode=='neurips':
  start=html.find('Accepted workshops');part=html[start:] if start>=0 else ''
  for block in re.findall(r'<ol\b[^>]*>(.*?)</ol>',part,re.I|re.S):items+=anchors(block)
 elif mode=='iclr':
  start=html.find('Accepted Workshops at ICLR');part=html[start:]
  block=re.search(r'<table\b[^>]*>(.*?)</table>',part,re.I|re.S)
  if block:items=anchors(block[1])
 elif mode=='icml':
  start=re.search(r'<h[23][^>]*>\s*(?:<[^>]+>)*Workshops(?:</[^>]+>)*\s*</h[23]>',html,re.I)
  part=html[start.end():] if start else ''
  end=part.find('Related Posts');part=part[:end] if end>=0 else part
  for block in re.findall(r'<(?:ol|ul)\b[^>]*>(.*?)</(?:ol|ul)>',part,re.I|re.S):
   for row in re.findall(r'<li\b[^>]*>(.*?)</li>',block,re.I|re.S):
    links=anchors(row);items.append((plain(row),links[0][1] if links else config['source']))
 elif mode=='cvpr':
  for row in re.findall(r'<tr\b[^>]*>(.*?)</tr>',html,re.I|re.S):
   cells=re.findall(r'<td\b[^>]*>(.*?)</td>',row,re.I|re.S)
   if len(cells)<3:continue
   title=re.search(r'<strong[^>]*>(.*?)</strong>',cells[0],re.I|re.S)
   if not title:continue
   links=anchors(cells[0]);items.append((plain(title[1]),links[0][1] if links else config['source']))
 else:
  level='5' if mode=='acl' else '3'
  for body in re.findall(r'<h'+level+r'\b[^>]*>(.*?)</h'+level+r'>',html,re.I|re.S):
   links=anchors(body);title=plain(body)
   if title and 'workshop' in title.lower() or (title and mode=='eacl'):items.append((title,links[0][1] if links else config['source']))
 result=[];seen=set()
 for title,url in items:
  url=urljoin(config['source'],url)
  if not url.startswith(('https://','http://')) or len(title)<3:continue
  identity=f"{config['parent']}:{config['year']}:{url}:{title}"
  if identity in seen:continue
  seen.add(identity);result.append({'id':hashlib.sha256(identity.encode()).hexdigest()[:16],'title':title,'url':url})
 return result

def main():
 path=ROOT/'data/workshop-catalog.json';old=json.loads(path.read_text(encoding='utf-8')) if path.exists() else {'groups':[]}
 previous={(g['parent'],g['year']):g for g in old['groups']};now=datetime.now(timezone.utc).isoformat(timespec='seconds');groups=[]
 for config in SOURCES:
  prior=previous.get((config['parent'],config['year']),{});group={**config,'checked_at':now}
  try:
   content,_=fetch(config['source']);items=extract(config,content.decode('utf-8',errors='replace'))
   if not items:raise ValueError('Official directory structure not recognized')
   group.update(items=items,status='synced',added=len({x['id'] for x in items}-{x['id'] for x in prior.get('items',[])}),removed=len({x['id'] for x in prior.get('items',[])}-{x['id'] for x in items}))
  except Exception as e:group.update(items=prior.get('items',[]),status='error',message=str(e)[:180])
  groups.append(group)
 data={'checked_at':now,'groups':groups};path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');(ROOT/'catalog.js').write_text('window.WORKSHOP_CATALOG = '+json.dumps(data,ensure_ascii=False)+';\n',encoding='utf-8')
 print(json.dumps([{'parent':g['parent'],'year':g['year'],'count':len(g['items']),'status':g['status']} for g in groups]))
if __name__=='__main__':main()
