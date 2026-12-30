"""Create the actual human-printable geometry; no cutter, printer or machine commands."""
from pathlib import Path
import xml.etree.ElementTree as ET
import hashlib,json
R=Path(__file__).resolve().parent
D=R/'design'
svg='''<svg xmlns="http://www.w3.org/2000/svg" width="130mm" height="75mm" viewBox="0 0 130 75">
<rect width="130" height="75" fill="#fffdf4"/>
<g stroke="#283d34" fill="none" stroke-width=".35">
<rect id="target" x="15" y="18" width="30" height="20"/>
<path id="scale100" d="M15 61 H115"/>
<path d="M15 58V64M25 59V63M35 59V63M45 59V63M55 59V63M65 58V64M75 59V63M85 59V63M95 59V63M105 59V63 M115 58V64"/>
<path d="M15 15V12M45 15V12M15 13.5H45 M12 18H9M12 38H9M10.5 18V38"/>
</g><g fill="#283d34" font-family="sans-serif" font-size="3.4">
<text x="15" y="7" font-weight="bold" font-size="4.2">GENESIS QUARRY 002 · REFERENCE GAUGE</text>
<text x="30" y="12" text-anchor="middle">30 mm</text><text x="7" y="28" text-anchor="middle" transform="rotate(-90 7 28)">20 mm</text>
<text x="55" y="23" font-weight="bold">Compare; don't force.</text><text x="55" y="29">Paper pattern only.</text><text x="55" y="35">Not a precision or safety gauge.</text>
<text x="15" y="48">Print at actual size (100%); measure the scale yourself.</text><text x="15" y="53">If the line is not 100 mm, do not use the outline.</text>
<text x="65" y="69" text-anchor="middle">100 mm scale check</text></g></svg>'''
(D/'reference-gauge.svg').write_text(svg)
r=ET.fromstring(svg);q=r.find(".//*[@id='target']");line=r.find(".//*[@id='scale100']")
assert r.attrib['width']=='130mm' and r.attrib['viewBox']=='0 0 130 75' and [float(q.attrib[x]) for x in ('width','height')]==[30,20] and line.attrib['d']=='M15 61 H115'
receipt={'schema':'genesis-quarry.gauge-design/v1','svg_sha256':hashlib.sha256((D/'reference-gauge.svg').read_bytes()).hexdigest(),'nominal_mm':[30,20],'scale_mm':100,'verified':'declared SVG geometry only','physical_print':False}
(D/'gauge-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(receipt)
