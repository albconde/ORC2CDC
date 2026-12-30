# effects.py THE_CONVERTERS_TOOLS PS2.iso: the table of pnd/pnd_sfx.h, where each effect of SFX.DAT is in the image
import sys,struct,io,contextlib
T=sys.argv[1]; ISO=sys.argv[2]; sys.path.insert(0,T); sys.dont_write_bytecode=True
import conv_sonido as c
from ps2.iso import Iso
import os,tempfile; p=ISO; V=tempfile.mkdtemp()+'/'
raw=[]; od=c.dec_psx
def rec(d): raw.append(bytes(d)); return od(d)
c.dec_psx=rec; c.voces=lambda *a,**k:None
with contextlib.redirect_stdout(io.StringIO()): sys.argv=['x',p,V+'pcm','--pcm16']; c.main()
a=open(V+'pcm/SFX.DAT','rb').read(); n,_,om=struct.unpack('<3I',a[4:16]); assert n==len(raw)==41
iso=Iso(p); f=iso.fich['SOUND.PS2']; print('SOUND.PS2',f); m=iso.m; w=0
rows=[]; carry=0; h=0x811c9dc5
for k in range(n):
    x=struct.unpack('<12s5IBBH',a[om+36*k:om+36*k+36]); r=raw[k]; assert x[2]==len(r)//16*28*2
    o=m.find(r,f[0],f[0]+f[1]); assert o>0
    rows.append((o,len(r)//16)); w+=len(r)
    if x[7]:
        two=od(r+r); one=two[:len(two)//2]; sec=two[len(two)//2:]; d=max(abs(i-j) for i,j in zip(one,sec)); fl=r[0]>>4; carry+=d>0
        if d>0: print(x[0].rstrip(b'\0').decode(),'first block filter',fl,'second time differs by',d,'for',sum(i!=j for i,j in zip(one,sec)))
    for ch in r: h=(h^ch)*0x1000193&0xffffffff
print(w,'bytes, sum %08x, loops that depend on what came before: %d'%(h,carry)); print(', '.join('{ %d, %d }'%r for r in rows))
