# Repack: read original UnityWebData + bundle, substitute modified files, write new UnityWebData.
import struct, sys, os, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unbundle_lib import read_bundle
def write_bundle(hdr, files, tmpdir):
    # files: list of (name, flags, bytes) in stream order
    stream = b''.join(b for _, _, b in files)
    sp = os.path.join(tmpdir, 'stream.bin'); open(sp, 'wb').write(stream)
    BS = 131072
    subprocess.check_call([os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lz4c'), 'c', sp, sp + '.lz4', str(BS)])
    sizes = open(sp + '.lz4.sizes', 'rb').read(); comp = open(sp + '.lz4', 'rb').read()
    nb = len(sizes) // 8
    bi = bytearray(b'\0' * 16) + struct.pack('>I', nb)
    for k in range(nb):
        u, c = struct.unpack_from('<II', sizes, 8 * k)
        bi += struct.pack('>IIH', u, c, 2)
    bi += struct.pack('>I', len(files)); off = 0
    for name, flags, b in files:
        bi += struct.pack('>QQI', off, len(b), flags) + name.encode() + b'\0'; off += len(b)
    head = b'UnityFS\0' + struct.pack('>I', 7) + b'5.x.x\0' + hdr['engine'] + b'\0'
    fixed_len = len(head) + 20
    pad = (-fixed_len) % 16
    total = fixed_len + pad + len(bi) + len(comp)
    out = head + struct.pack('>QIII', total, len(bi), len(bi), 0x40) + b'\0' * pad + bytes(bi) + comp
    assert len(out) == total
    return out
def write_webdata(entries):
    # entries: list of (name, bytes)
    hs = 20 + sum(12 + len(n.encode()) for n, _ in entries)
    hdr = bytearray(b'UnityWebData1.0\0' + struct.pack('<I', hs)); off = hs
    for n, b in entries:
        hdr += struct.pack('<III', off, len(b), len(n.encode())) + n.encode(); off += len(b)
    return bytes(hdr) + b''.join(b for _, b in entries)
if __name__ == '__main__':
    src, moddir, dst = sys.argv[1:4]
    data = open(src, 'rb').read()
    hs = struct.unpack_from('<I', data, 16)[0]; p = 20; entries = []
    while p < hs:
        off, sz, nl = struct.unpack_from('<III', data, p); p += 12
        entries.append([data[p:p+nl].decode(), data[off:off+sz]]); p += nl
    for e in entries:
        if e[0] == 'data.unity3d':
            hdr, files = read_bundle(e[1])
            newfiles = []
            for name, flags, b in files:
                mp = os.path.join(moddir, name.replace('/', '_'))
                if os.path.exists(mp):
                    b = open(mp, 'rb').read(); print('replaced', name, len(b))
                newfiles.append((name, flags, b))
            e[1] = write_bundle(hdr, newfiles, os.path.dirname(os.path.abspath(dst)))
    open(dst, 'wb').write(write_webdata(entries))
    print('wrote', dst, os.path.getsize(dst))
