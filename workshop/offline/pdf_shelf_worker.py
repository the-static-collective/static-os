"""Bounded standalone PDF-text derivative. No rendering or OCR."""
import io,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'donors/pdf'))
from pypdf import PdfReader
raw=sys.stdin.buffer.read(16*1024*1024+1)
if len(raw)>16*1024*1024:raise ValueError('PDF exceeds bound.')
pdf=PdfReader(io.BytesIO(raw),strict=False)
if pdf.is_encrypted:raise ValueError('Encrypted PDF held.')
parts=[];chars=0
for n,p in enumerate(pdf.pages):
 if n>=120:break
 t=p.extract_text() or ''
 if t.strip():
  text=f'\n[Page {n+1}]\n'+t
  remaining=1_000_000-chars
  parts.append(text[:remaining]);chars+=len(parts[-1])
  if chars>=1000000:break
print(json.dumps({'body':''.join(parts),'pages':len(pdf.pages),'scanned_pages':min(n+1 if len(pdf.pages) else 0,120),'truncated':len(pdf.pages)>120 or chars>=1000000},ensure_ascii=True))
