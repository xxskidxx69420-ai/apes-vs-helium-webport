import struct,sys
class R:
    def __init__(s,b,p=0): s.b=b; s.p=p
    def i(s): v=struct.unpack_from('<i',s.b,s.p)[0]; s.p+=4; return v
    def u(s): v=struct.unpack_from('<I',s.b,s.p)[0]; s.p+=4; return v
    def f(s): v=struct.unpack_from('<f',s.b,s.p)[0]; s.p+=4; return v
    def q(s): v=struct.unpack_from('<q',s.b,s.p)[0]; s.p+=8; return v
    def u8(s): v=s.b[s.p]; s.p+=1; return v
    def al(s): s.p=(s.p+3)&~3
    def s(s_):
        n=s_.i(); v=s_.b[s_.p:s_.p+n]; s_.p+=n; s_.al(); return v.decode('utf8','replace')
    def pptr(s): return (s.i(), s.q())
def load(fn, full=False):
    d=open(fn,'rb').read()
    msize,fsize,ver,doff=struct.unpack_from('>IIII',d,0)
    p=20; e=d.index(b'\0',p); p=e+1
    plat,tt=struct.unpack_from('<iB',d,p); p+=5
    tc=struct.unpack_from('<i',d,p)[0]; p+=4
    types=[]
    for _ in range(tc):
        cid,strip,sidx=struct.unpack_from('<iBh',d,p); p+=7
        if cid==114 or cid<0: p+=16
        p+=16; types.append(cid)
    oc=struct.unpack_from('<i',d,p)[0]; p+=4
    objs=[]; tablepos=[]
    for _ in range(oc):
        p=(p+3)&~3
        tablepos.append(p)
        pid,bs,bz,ti=struct.unpack_from('<qIIi',d,p); p+=20
        objs.append((pid,doff+bs,bz,types[ti]))
    sc=struct.unpack_from('<i',d,p)[0]; p+=4
    for _ in range(sc):
        p=(p+3)&~3; p+=12
    ec=struct.unpack_from('<i',d,p)[0]; p+=4
    ext=[]
    for _ in range(ec):
        e=d.index(b'\0',p); p=e+1; p+=20; e=d.index(b'\0',p); ext.append(d[p:e].decode()); p=e+1
    if full: return d,objs,ext,dict(doff=doff,tablepos=tablepos,types=types)
    return d,objs,ext
def material(d,off):
    r=R(d,off); m={}
    m['name']=r.s(); m['shader']=r.pptr(); m['kw']=r.s(); r.u(); r.u8(); r.u8(); r.al(); m['rq']=r.i()
    n=r.i(); m['tags']={}
    for _ in range(n): k=r.s(); m['tags'][k]=r.s()
    n=r.i(); [r.s() for _ in range(n)]
    n=r.i(); m['tex']={}
    for _ in range(n):
        k=r.s(); t=r.pptr(); sc=(r.f(),r.f()); of=(r.f(),r.f()); m['tex'][k]=t
    n=r.i(); m['floats']={}
    for _ in range(n): k=r.s(); m['floats'][k]=r.f()
    n=r.i(); m['colors']={}
    for _ in range(n): k=r.s(); m['colors'][k]=tuple(round(r.f(),3) for _ in range(4))
    m['end']=r.p
    return m
