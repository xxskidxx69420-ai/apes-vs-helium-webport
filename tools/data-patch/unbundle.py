import struct, sys, os
def lz4(src, usize):
    dst=bytearray(); i=0; n=len(src)
    while i<n:
        t=src[i]; i+=1; l=t>>4
        if l==15:
            while True:
                b=src[i]; i+=1; l+=b
                if b!=255: break
        dst+=src[i:i+l]; i+=l
        if i>=n: break
        off=src[i]|(src[i+1]<<8); i+=2; m=t&15
        if m==15:
            while True:
                b=src[i]; i+=1; m+=b
                if b!=255: break
        m+=4; s=len(dst)-off
        if off>=m: dst+=dst[s:s+m]
        else:
            for k in range(m): dst.append(dst[s+k])
    return bytes(dst)
d=open(sys.argv[1],"rb").read(); o=int(sys.argv[3]); d=d[o:o+int(sys.argv[4])]
p=0
def cstr():
    global p; e=d.index(b'\0',p); s=d[p:e]; p=e+1; return s
cstr(); struct.unpack_from('>I',d,p); p+=4; cstr(); cstr()
size,csz,usz,flags=struct.unpack_from('>QIII',d,p); p+=20
p=(p+15)&~15
bi=lz4(d[p:p+csz],usz); p+=csz
if flags & 0x200: p=(p+15)&~15
q=16; nb=struct.unpack_from('>I',bi,q)[0]; q+=4
out=bytearray()
for _ in range(nb):
    u,c,fl=struct.unpack_from('>IIH',bi,q); q+=10
    blk=d[p:p+c]; p+=c
    out+= lz4(blk,u) if fl&0x3f in (2,3) else blk
nn=struct.unpack_from('>I',bi,q)[0]; q+=4
od=sys.argv[2]; os.makedirs(od,exist_ok=True)
for _ in range(nn):
    off,sz,fl=struct.unpack_from('>QQI',bi,q); q+=20
    e=bi.index(b'\0',q); name=bi[q:e].decode(); q=e+1
    print(name,sz)
    open(os.path.join(od,name.replace('/','_')),'wb').write(out[off:off+sz])
