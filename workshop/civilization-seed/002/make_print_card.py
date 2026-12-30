"""Optional PDF carrier; uses exact vector dimensions, never sends a print job."""
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.pagesizes import letter
from reportlab.lib.colors import HexColor
from pathlib import Path
R=Path(__file__).resolve().parent
p=R/'design/Genesis-Quarry-002-Gauge.pdf'
c=canvas.Canvas(str(p),pagesize=letter,invariant=1);W,H=letter
ink=HexColor('#233b33');muted=HexColor('#52766a');rust=HexColor('#9b4f31')
c.setFillColor(ink);c.setFont('Helvetica-Bold',11);c.drawString(20*mm,H-20*mm,'CIVILIZATION SEED 002 / THE GROWING WORKSHOP')
c.setFont('Times-Bold',30);c.drawString(20*mm,H-35*mm,'Make a tool that makes more.')
c.setFont('Helvetica',10);c.drawString(20*mm,H-44*mm,'Reference gauge for a noncritical craft-layout learning specimen.')
x=22*mm;y=H-82*mm
c.setStrokeColor(ink);c.setLineWidth(.35*mm);c.rect(x,y,30*mm,20*mm,stroke=1,fill=0)
c.setFont('Helvetica-Bold',10);c.drawCentredString(x+15*mm,y+23*mm,'30 mm');c.drawRightString(x-3*mm,y+9*mm,'20 mm')
c.setFont('Helvetica',10);c.drawString(65*mm,y+14*mm,'Compare two clean, already-separated, blunt tabs.')
c.drawString(65*mm,y+8*mm,'Use a separate ruler to check this template.')
c.drawString(65*mm,y+2*mm,'Do not force a fit. Do not cut or process unknowns.')
sy=H-102*mm;c.line(x,sy,x+100*mm,sy)
for i in range(11):c.line(x+10*i*mm,sy-2*mm,x+10*i*mm,sy+2*mm)
c.drawCentredString(x+50*mm,sy-7*mm,'100 mm verification line — print at Actual Size / 100%')
c.setFillColor(rust);c.setFont('Helvetica-Bold',11);c.drawString(x,sy-20*mm,'HOLD if the scale is wrong, material is unknown, or permission is missing.')
c.setFillColor(ink);c.setFont('Helvetica',10)
lines=['1. A clean flat board and removable labels make a sorting station.',
'2. A marked paper reference turns it into a repeatable comparison station.',
'3. Record separately which parts are known, which match and which remain held.',
'4. Keep the gauge after each use. Never spend the same material twice.',
'5. A new batch gets its own observations and separate permission check.',
'',
'Digital specimen: 0 pairs without growth; 2 pairs with growth; 1 further pair after cold return.',
'All input quantities, measurements and manufacture states are fictional/simulated.',
'This is not an engineered fit gauge or a certification of component suitability.']
for i,line in enumerate(lines):c.drawString(x,sy-(32+i*6)*mm,line)
c.setFont('Helvetica-Oblique',9);c.setFillColor(muted);c.drawString(x,20*mm,'Genesis Quarry / private field card / no physical manufacture established.')
c.showPage();c.save()
print(p)
