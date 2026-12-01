# Minimal editor for Unity 2019.4 serialized files (format version 21).
import struct
from sf import load, material, R
class SF:
    def __init__(self, fn):
        self.d = bytearray(open(fn, 'rb').read())
        _, self.objs, self.ext, info = load(fn, full=True)
        self.doff = info['doff']; self.tablepos = info['tablepos']; self.types = info['types']
        self.index = {o[0]: i for i, o in enumerate(self.objs)}
    def hdr(self):
        return list(struct.unpack_from('>IIII', self.d, 0))
    def obj(self, pid):
        pid_, off, sz, cid = self.objs[self.index[pid]]
        return bytes(self.d[off:off+sz])
    def _append(self, data):
        while len(self.d) % 16: self.d.append(0)
        start = len(self.d); self.d += data
        return start
    def set_obj(self, pid, data):
        i = self.index[pid]; tp = self.tablepos[i]
        start = self._append(data)
        struct.pack_into('<II', self.d, tp + 8, start - self.doff, len(data))
        o = self.objs[i]; self.objs[i] = (o[0], start, len(data), o[3])
        self._fix_size()
    def add_obj(self, pid, class_id, data):
        ti = self.types.index(class_id)
        msize, fsize, ver, doff = self.hdr()
        meta_end = 20 + msize; pad = doff - meta_end
        ins = self.tablepos[-1] + 20
        count_pos = self.tablepos[0] - 4
        while struct.unpack_from('<i', self.d, count_pos)[0] != len(self.objs): count_pos -= 1
        struct.pack_into('<i', self.d, count_pos, len(self.objs) + 1)
        self.d[ins:ins] = struct.pack('<qIIi', pid, 0, 0, ti)
        if pad >= 20:
            del self.d[meta_end + 20:meta_end + 40]   # eat 20 bytes of the old padding
            new_doff = doff
        else:
            self.d[doff + 20:doff + 20] = b'\0' * 12   # data moves by 32 (keeps 16-byte alignment)
            new_doff = doff + 32
        struct.pack_into('>I', self.d, 0, msize + 20); struct.pack_into('>I', self.d, 12, new_doff)
        sh = new_doff - doff
        self.doff = new_doff
        self.tablepos = self.tablepos + [ins]
        self.objs = [(a, b + sh, c, e) for a, b, c, e in self.objs] + [(pid, 0, 0, class_id)]
        self.index[pid] = len(self.objs) - 1
        self.set_obj(pid, data)
    def _fix_size(self):
        struct.pack_into('>I', self.d, 4, len(self.d))
    def save(self, fn):
        self._fix_size(); open(fn, 'wb').write(self.d)
def wstr(s):
    b = s.encode(); out = struct.pack('<i', len(b)) + b
    return out + b'\0' * ((-len(out)) % 4)
def write_material(m, raw):
    """Serialize a material dict produced by sf.material (with extra raw fields kept from the original)."""
    r = R(raw, 0); r.s(); r.pptr(); r.s()
    mid_start = r.p  # lightmap flags .. custom render queue (fixed 12 bytes)
    mid = raw[mid_start:mid_start + 8] + struct.pack('<i', m['rq'])
    out = bytearray(wstr(m['name']) + struct.pack('<iq', *m['shader']) + wstr(m['kw']) + mid)
    out += struct.pack('<i', len(m['tags']))
    for k, v in m['tags'].items(): out += wstr(k) + wstr(v)
    out += struct.pack('<i', len(m.get('disabled', [])))
    for k in m.get('disabled', []): out += wstr(k)
    out += struct.pack('<i', len(m['tex']))
    for k, (pp, sc, of) in m['texfull'].items():
        out += wstr(k) + struct.pack('<iq', *pp) + struct.pack('<ffff', *sc, *of)
    out += struct.pack('<i', len(m['floats']))
    for k, v in m['floats'].items(): out += wstr(k) + struct.pack('<f', v)
    out += struct.pack('<i', len(m['colors']))
    for k, v in m['colors'].items(): out += wstr(k) + struct.pack('<ffff', *v)
    return bytes(out)
def read_material(raw):
    r = R(raw, 0); m = {}
    m['name'] = r.s(); m['shader'] = r.pptr(); m['kw'] = r.s(); r.u(); r.u8(); r.u8(); r.al(); m['rq'] = r.i()
    n = r.i(); m['tags'] = {}
    for _ in range(n): k = r.s(); m['tags'][k] = r.s()
    n = r.i(); m['disabled'] = [r.s() for _ in range(n)]
    n = r.i(); m['texfull'] = {}
    for _ in range(n):
        k = r.s(); pp = r.pptr(); sc = (r.f(), r.f()); of = (r.f(), r.f()); m['texfull'][k] = (pp, sc, of)
    m['tex'] = m['texfull']
    n = r.i(); m['floats'] = {}
    for _ in range(n): k = r.s(); m['floats'][k] = r.f()
    n = r.i(); m['colors'] = {}
    for _ in range(n): k = r.s(); m['colors'][k] = tuple(r.f() for _ in range(4))
    assert r.p == len(raw), (r.p, len(raw))
    return m

def add_external(s, path):
    """Append an external file reference; returns its fileID. Uses header padding (data offset unchanged)."""
    p = s.tablepos[-1] + 20
    sc = struct.unpack_from('<i', s.d, p)[0]; p += 4
    for _ in range(sc): p = (p + 3) & ~3; p += 12
    cpos = p; ec = struct.unpack_from('<i', s.d, p)[0]; p += 4
    for _ in range(ec):
        p = s.d.index(b'\0', p) + 1; p += 20; p = s.d.index(b'\0', p) + 1
    entry = b'\0' + b'\0' * 16 + struct.pack('<i', 0) + path.encode() + b'\0'
    msize, fsize, ver, doff = s.hdr()
    assert doff - (20 + msize) >= len(entry), 'no padding room'
    s.d[p:p] = entry
    del s.d[20 + msize + len(entry):20 + msize + 2 * len(entry)]
    struct.pack_into('<i', s.d, cpos, ec + 1)
    struct.pack_into('>I', s.d, 0, msize + len(entry))
    s.ext.append(path)
    return len(s.ext)
