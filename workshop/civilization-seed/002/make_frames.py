"""Synthetic observation stimulus only; never a real camera or custody assertion."""
from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parent
def image(w,h,dx=0,dy=0):
 W,H=160,120;s=4; x0=9+dx;y0=9+dy
 raw=bytearray([255])*(W*H)
 for y in range(y0,y0+h*s):raw[y*W+x0:y*W+x0+w*s]=b'\x00'*(w*s)
 return f'P5\n{W} {H}\n255\n'.encode()+raw
# Different origins and a width counterexample. G/H/I visually match but are not usable.
dims={'A':(30,20,0,4),'B':(30,20,6,1),'C':(30,20,2,6),'D':(30,20,3,0),'E':(30,20,7,2),'F':(32,20,0,0),'G':(30,20,2,5),'H':(30,20,4,3),'I':(30,20,1,1),'J':(30,20,5,1),'K':(30,20,1,6),'L':(30,21,2,3),'calibration':(30,20,0,1),'calibration-bad':(28,20,0,1)}
out=R/'fixtures/frames';out.mkdir(exist_ok=True)
for k,v in dims.items():(out/(k+'.pgm')).write_bytes(image(*v))
print('Generated',len(dims),'explicitly synthetic image stimuli.')
