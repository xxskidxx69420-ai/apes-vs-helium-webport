import sys,struct; sys.path.insert(0,'.')
from sf import *
def parse_mesh(d,off):
    r=R(d,off); m={'name':r.s()}
    n=r.i(); subs=[]
    for _ in range(n):
        subs.append(struct.unpack_from('<IIiIII',d,r.p)); r.p+=48
    m['subs']=subs
    # blendshapes
    n=r.i(); r.p+=n*40   # BlendShapeVertex: v3,n3,t3,index = 40
    n=r.i(); r.p+=n*12   # MeshBlendShape: firstVertex,vertexCount,hasNormals,hasTangents(+align) =12
    n=r.i()
    for _ in range(n): r.s(); r.p+=12   # channel: name, nameHash, frameIndex, frameCount
    n=r.i(); r.p+=n*4
    n=r.i(); r.p+=n*64  # bindpose
    n=r.i(); r.p+=n*4   # bone hashes
    r.u()  # root bone hash
    n=r.i(); r.p+=n*24  # bones AABB
    n=r.i(); r.p+=n*4
    comp=r.u8(); r.u8(); r.u8(); r.u8(); r.al()
    m['comp']=comp
    m['ifmt']=r.i()
    n=r.i(); m['ib']=(r.p,n); r.p+=n; r.al()
    vc=r.u(); n=r.i(); ch=[]
    for _ in range(n): ch.append(tuple(d[r.p:r.p+4])); r.p+=4
    n=r.i(); m['vb']=(r.p,n); r.p+=n; r.al()
    m['vc']=vc; m['channels']=ch
    return m
