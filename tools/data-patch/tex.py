import sys,struct; sys.path.insert(0,'.')
from sf import *
import numpy as np
def parse_tex(d,off):
    r=R(d,off); t={'name':r.s()}; r.i(); r.i()
    t['w']=r.i(); t['h']=r.i(); t['cs']=r.i(); t['fmt']=r.i(); t['mips']=r.i(); r.i(); r.i(); r.i(); t['dim']=r.i()
    t['settings_pos']=r.p; r.p+=24; r.i(); t['colorspace']=r.i()
    n=r.i(); t['data']=(r.p,n); r.p+=n; r.al()
    t['stream']=(r.u(),r.u(),r.s()); t['end']=r.p
    return t
def dxt1(buf,w,h):
    out=np.zeros((h,w,4),np.uint8); p=0
    def c565(c): return np.array([((c>>11)&31)*255//31,((c>>5)&63)*255//63,(c&31)*255//31,255],np.int32)
    for by in range(0,h,4):
        for bx in range(0,w,4):
            c0,c1,bits=struct.unpack_from('<HHI',buf,p); p+=8
            a=c565(c0); b=c565(c1)
            if c0>c1: pal=[a,b,(2*a+b)//3,(a+2*b)//3]
            else: pal=[a,b,(a+b)//2,np.array([0,0,0,0])]
            for i in range(16):
                out[by+i//4,bx+i%4]=pal[(bits>>(2*i))&3]
    return out
