import struct, subprocess, os, tempfile
LZ4C = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lz4c')
def _lz4d(src, usize):
    with tempfile.TemporaryDirectory() as t:
        a = os.path.join(t, 'a'); b = os.path.join(t, 'b'); open(a, 'wb').write(src)
        subprocess.check_call([LZ4C, 'd', a, str(usize), b]); return open(b, 'rb').read()
def read_bundle(d):
    p = 0
    def cstr():
        nonlocal p; e = d.index(b'\0', p); s = d[p:e]; p = e + 1; return s
    cstr(); p += 4; cstr(); engine = cstr()
    size, csz, usz, flags = struct.unpack_from('>QIII', d, p); p += 20
    p = (p + 15) & ~15
    bi = d[p:p+csz] if flags & 0x3f == 0 else _lz4d(d[p:p+csz], usz); p += csz
    q = 16; nb = struct.unpack_from('>I', bi, q)[0]; q += 4
    chunks = []
    for _ in range(nb):
        u, c, fl = struct.unpack_from('>IIH', bi, q); q += 10
        blk = d[p:p+c]; p += c
        chunks.append(_lz4d(blk, u) if fl & 0x3f in (2, 3) else blk)
    stream = b''.join(chunks)
    nn = struct.unpack_from('>I', bi, q)[0]; q += 4; files = []
    for _ in range(nn):
        off, sz, fl = struct.unpack_from('>QQI', bi, q); q += 20
        e = bi.index(b'\0', q); name = bi[q:e].decode(); q = e + 1
        files.append((name, fl, stream[off:off+sz]))
    return {'engine': engine, 'flags': flags}, files
