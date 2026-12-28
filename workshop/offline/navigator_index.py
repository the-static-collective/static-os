"""Parse official public navigation tables as headings only, never HTML execution or legal interpretation."""
from html.parser import HTMLParser
from urllib.parse import urljoin,urlsplit
from pathlib import Path
import hashlib,json,re
ROOT=Path(__file__).resolve().parent/'navigator-index-032'
STAMP='2026-12-27'
PUBLISHER='Minnesota Revisor of Statutes'
def digest(raw):return hashlib.sha256(raw).hexdigest()
def norm(t):return ' '.join(t.split())
class Parser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.rows=[];self.links=[];self.row=None;self.cell=None;self.link=None;self.heading=None;self.cardtitle='';self.cards=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='tr':self.row=[];self.cell=None
        elif tag=='td' and self.row is not None:self.cell={'text':[],'links':[],'class':a.get('class','')}
        elif tag=='a' and a.get('href'):self.link={'href':a['href'],'text':[],'class':a.get('class','')}
        elif tag=='button' and 'expandable-card__heading-button' in a.get('class',''):self.heading=[]
    def handle_data(self,data):
        if self.cell is not None:self.cell['text'].append(data)
        if self.link is not None:self.link['text'].append(data)
        if self.heading is not None:self.heading.append(data)
    def handle_endtag(self,tag):
        if tag=='a' and self.link is not None:
            v={**self.link,'text':norm(''.join(self.link['text']))}
            self.links.append(v)
            if self.cell is not None:self.cell['links'].append(v)
            if 'expandable-card__link' in v['class'] and self.cardtitle:
                self.cards.append({'title':self.cardtitle,'href':v['href']});self.cardtitle=''
            self.link=None
        elif tag=='td' and self.cell is not None and self.row is not None:
            self.row.append({**self.cell,'text':norm(''.join(self.cell['text']))});self.cell=None
        elif tag=='tr' and self.row is not None:self.rows.append(self.row);self.row=None;self.cell=None
        elif tag=='button' and self.heading is not None:self.cardtitle=norm(''.join(self.heading));self.heading=None
def parse(raw):
    p=Parser();p.feed(raw.decode('utf-8'));return p
def section_records(path):
    raw=path.read_bytes();chapter=path.name.split('.')[0];p=parse(raw);url=f'https://www.revisor.mn.gov/statutes/2026/cite/{chapter}'
    assert '2026 Minnesota Statutes' in raw.decode('utf-8') and re.search(r'class="chapter_title">CHAPTER\s+'+re.escape(chapter)+r'\.',raw.decode('utf-8'),re.I),f'Unexpected chapter {chapter}'
    out=[]
    for row in p.rows:
        if len(row)!=2:continue
        cid=row[0]['text'];title=row[1]['text']
        if not re.fullmatch(re.escape(chapter)+r'\.[0-9]+(?:-[0-9]+)?[A-Z]?',cid) or not title:continue
        href=next((l['href'] for l in row[0]['links'] if l['text']==cid and l['href']=='/statutes/cite/'+cid),None)
        if not href:continue
        status='inactive-heading' if 'inactive' in row[1]['class'] or re.match(r'\s*\[(Repealed|Renumbered|Expired|Transferred|Obsolete)',title,re.I) else 'heading-only'
        out.append({'id':'mn-sec-'+cid,'jurisdiction':'MN','kind':'Statute heading','label':cid+' · '+title,'chapter':chapter,'section':cid,'title':title,'status':status,'url':f'https://www.revisor.mn.gov/statutes/2026/cite/{cid}','observed_href':urljoin(url,href),'source_url':url,'captured':STAMP,'edition':2026,'source_sha256':digest(raw),'publisher':PUBLISHER})
    if not out:raise ValueError('No section headings parsed from '+chapter)
    if len(set(x['id'] for x in out))!=len(out):raise ValueError('Duplicate headings')
    return out
def parts_records(path):
    raw=path.read_bytes();out=[]
    for row in parse(raw).rows:
        if len(row)!=2:continue
        for l in row[0]['links']:
            if l['href'].startswith('https://www.revisor.mn.gov/statutes/part/') and row[1]['text']:
                out.append({'id':'mn-part-'+str(len(out)+1),'jurisdiction':'MN','kind':'Statute index part','label':l['text']+' · '+row[1]['text'],'title':row[1]['text'],'status':'heading-only','url':l['href'],'source_url':'https://www.revisor.mn.gov/statutes/','captured':STAMP,'edition':2026,'source_sha256':digest(raw),'publisher':PUBLISHER})
    return out
def court_records(help_raw,forms_raw):
    out=[]
    for row in parse(help_raw).cards:
        href=row['href'];title=row['title']
        if href.startswith('https://mncourts.gov/help-topic-sections/') and title:out.append({'id':'mn-help-'+href.split('/')[-1],'jurisdiction':'MN','kind':'Court help topic','label':title,'title':title,'status':'directory-label-only','url':href,'source_url':'https://mncourts.gov/help-topic-sections','captured':STAMP,'source_sha256':digest(help_raw),'publisher':'Minnesota Judicial Branch'})
    seen=set()
    for l in parse(forms_raw).links:
        href=l['href'];title=l['text']
        if not re.fullmatch(r'https://mncourts.gov/getforms/[a-z0-9-]+',href) or not title or href in seen:continue
        seen.add(href)
        out.append({'id':'mn-form-'+href.split('/')[-1],'jurisdiction':'MN','kind':'Court forms category','label':title,'title':title,'status':'directory-label-only','url':href,'source_url':'https://mncourts.gov/getforms','captured':STAMP,'source_sha256':digest(forms_raw),'publisher':'Minnesota Judicial Branch'})
    return out
