"""New geometry adapter using the same native CadQuery/OCCT engine as Fabrication Crossing.
Produces only passive board envelope, not a toolpath or printer command."""
from pathlib import Path
import json,hashlib
import cadquery as cq
R=Path(__file__).resolve().parent
p=json.loads((R/'evidence/plan.json').read_text()); assert p['selected']=='wood-reuse'
d=R/'design';d.mkdir(exist_ok=True)
shape=cq.Workplane('XY').box(120,80,8,centered=(False,False,False))
assert shape.val().isValid() and len(shape.solids().vals())==1
cq.exporters.export(shape,str(d/'board.step'))
cq.exporters.export(shape,str(d/'board.stl'))
v=cq.importers.importStep(str(d/'board.step')).val()
b=v.BoundingBox();dim=[round(b.xlen,5),round(b.ylen,5),round(b.zlen,5)]
assert v.isValid() and dim==[120,80,8] and abs(v.Volume()-76800)<1e-4
# Flat, reusable paper layout. Dimensions matched to intact base; no cutting holes or structural joints.
svg='''<svg xmlns="http://www.w3.org/2000/svg" width="120mm" height="80mm" viewBox="0 0 120 80"><rect x=".3" y=".3" width="119.4" height="79.4" rx="2" fill="#fcf5df" stroke="#344b49" stroke-width=".6"/><g font-family="sans-serif" font-size="3" fill="#344b49"><text x="60" y="10" text-anchor="middle" font-size="4.5">SORT · KEEP · HOLD</text><path d="M40 17V65M80 17V65" fill="none" stroke="#56766f" stroke-dasharray="2 1"/><g text-anchor="middle"><text x="20" y="22">KNOWN</text><text x="60" y="22">COMPARE</text><text x="100" y="22">HOLD</text><text x="20" y="59">label &amp; count</text><text x="60" y="59">measure</text><text x="100" y="59">no use</text></g><rect x="2" y="2" width="8" height="8" fill="none" stroke="#b7793e"/><rect x="110" y="2" width="8" height="8" fill="none" stroke="#b7793e"/><path d="M10 72H110" stroke="#344b49" stroke-width=".5"/><text x="60" y="77" text-anchor="middle">100 mm reference · check actual printed scale</text></g></svg>'''
(d/'layout.svg').write_text(svg)
receipt={'schema':'genesis-quarry.cad/v1','engine':'CadQuery '+cq.__version__+' / OCCT','method':'new adapter; native CAD kernel; NOT signed Fabrication Crossing','dimensions_mm':dim,'volume_mm3':round(v.Volume(),6),'step_reimport_valid':True,'physical_manufacture':False,'toolpath_generated':False,'files':{x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in d.iterdir() if x.name!='receipt.json'}}
(d/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(receipt)
