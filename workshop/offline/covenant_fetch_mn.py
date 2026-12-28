"""Explicit opt-in retrieval of public editioned Minnesota Revisor PDFs only.

No document text, user facts, or arbitrary URL is transmitted. Save a new file, not execute.
"""
import argparse,urllib.request,urllib.error,urllib.parse,json,pathlib
from covenant_bench import valid_locator,extract_pdf,source_record,today
class SameEditionRedirect(urllib.request.HTTPRedirectHandler):
    def __init__(self,year,section):self.year=year;self.section=section
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        p=urllib.parse.urlsplit(newurl)
        stub=f'/statutes/{self.year}/'
        if p.scheme!='https' or p.netloc!='www.revisor.mn.gov' or not p.path.startswith(stub) or not p.path.endswith(f'/cite/{self.section}/pdf') or p.query or p.fragment:raise ValueError('Redirect outside selected official edition/section refused.')
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def fetch(year,section):
    section=section.upper();url=valid_locator(year,section)
    req=urllib.request.Request(url,headers={'User-Agent':'Static-Workshop-Covenant/031 public statute retrieval','Accept':'application/pdf'})
    op=urllib.request.build_opener(SameEditionRedirect(year,section))
    with op.open(req,timeout=25) as rsp:
        final=urllib.parse.urlsplit(rsp.geturl())
        if final.scheme!='https' or final.netloc!='www.revisor.mn.gov' or not final.path.startswith(f'/statutes/{year}/') or not final.path.endswith(f'/cite/{section}/pdf'):raise ValueError('Unexpected final URL.')
        content=rsp.read(2*1024*1024+1)
    txt=extract_pdf(content);r=source_record(content,txt,year,section,today())
    return content,r
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('year',type=int);p.add_argument('section');p.add_argument('output',type=pathlib.Path);p.add_argument('--confirm-public-fetch',action='store_true');a=p.parse_args()
    if not a.confirm_public_fetch:p.error('Explicit public-fetch confirmation required; no request was sent.')
    if a.output.suffix.lower()!='.pdf' or a.output.exists():p.error('Choose a NEW PDF filename.')
    raw,meta=fetch(a.year,a.section)
    with a.output.open('xb') as f:f.write(raw)
    print(json.dumps({'output':str(a.output),'pdf_sha256':meta['pdf_sha256'],'edition':meta['edition'],'section':meta['section'],'retrieved':meta['retrieved'],'url':meta['url'],'boundary':'Official HTTPS retrieval and header/text checked. No legal conclusion.'},indent=2))
