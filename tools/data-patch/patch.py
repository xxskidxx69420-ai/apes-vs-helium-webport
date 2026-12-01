# Builds patched copies of the webglboii serialized files into mods/.
import sys, os, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sfedit import SF, read_material, write_material, add_external
from sf import load
os.makedirs('mods', exist_ok=True)
PAL_PID = 106
TINT = float(os.environ.get('PAL_TINT', '1.0'))

# --- sharedassets0: palette texture, tree/model materials, in-game font material ---
s0 = SF('out/sharedassets0.assets')
d, objs, ext = load('avhout/sharedassets0.assets')
pal = [o for o in objs if o[0] == 21][0]
s0.add_obj(PAL_PID, 28, d[pal[1]:pal[1] + pal[2]])           # 'colour_palette' from the AVHPort build
# This build's shaders are empty placeholders; take the compiled TMP SDF shader from AVHPort.
TMP_PID = 107
sh = [o for o in objs if o[0] == 78][0]
shb = bytearray(d[sh[1]:sh[1] + sh[2]])
assert struct.unpack_from('<iiq', shb, len(shb) - 24) == (1, 0, 80)   # one dependency: AVHPort's mobile SDF fallback
struct.pack_into('<q', shb, len(shb) - 16, 73)                         # -> this build's mobile SDF shader
s0.add_obj(TMP_PID, 48, bytes(shb))
for pid in (2, 3):                                            # DefaultPalette, DefaultPaletteSpec
    raw = s0.obj(pid); m = read_material(raw)
    pp, sc, of = m['texfull']['_MainTex']; m['texfull']['_MainTex'] = ((0, PAL_PID), sc, of)
    m['colors']['_Color'] = (TINT, TINT, TINT, 1.0)
    m['kw'] = ''
    s0.set_obj(pid, write_material(m, raw))
raw = s0.obj(4); m = read_material(raw)                       # OETZTYP SDF Material
m['shader'] = (0, TMP_PID)                                    # real TextMeshPro/Distance Field (was GUI/Text Shader)
s0.set_obj(4, write_material(m, raw))
raw = s0.obj(6); m = read_material(raw)                       # Sea: flat light blue like the original (was gray Standard reflections)
m['shader'] = (0, 71); m['kw'] = ''; m['rq'] = -1; m['tags'] = {}
m['colors']['_Color'] = m['colors']['_BaseColor'] = (0.439, 0.805, 1.0, 1.0)
s0.set_obj(6, write_material(m, raw))

# --- all files: move materials off placeholder shaders ---
from convert import to_standard, to_particle
from sfedit import SF as _SF
DUMMY = {  # (file, shader pathID) of placeholder shaders, by kind
    ('sharedassets0.assets', 71): 'std',          # Universal Render Pipeline/Lit
    ('sharedassets1.assets', 480): 'std', ('sharedassets1.assets', 481): 'std',   # Shader Graphs/Cel-shaded
    ('sharedassets1.assets', 483): 'std', ('sharedassets1.assets', 478): 'std',   # unlit placeholder, CelShader7
    ('sharedassets1.assets', 477): 'part', ('sharedassets1.assets', 479): 'part', ('sharedassets1.assets', 482): 'part',
    ('sharedassets0.assets', 73): 'tmp', ('resources.assets', 32): 'tmp',
}
KEEP_UNLIT = {'Sand'}   # the flat look of the placeholder matches the intended look better than dim Standard lighting
files = {'sharedassets0.assets': s0}
for fn in ('sharedassets1.assets', 'sharedassets2.assets', 'sharedassets3.assets', 'resources.assets'):
    files[fn] = _SF('out/' + fn)
def ref(sf, fn, target_file, pid):
    if fn == target_file: return (0, pid)
    return (sf.ext.index(target_file) + 1, pid)
changed = []
for fn, sf in files.items():
    for pid_, off, sz, cid in list(sf.objs):
        if cid != 21: continue
        raw = sf.obj(pid_); m = read_material(raw)
        fid, spid = m['shader']
        tf = fn if fid == 0 else sf.ext[fid - 1]
        kind = DUMMY.get((tf, spid))
        if not kind: continue
        if m['name'] in KEEP_UNLIT: continue
        if kind == 'std':
            if m['name'] == 'Dark Red':
                to_standard(m, ref(sf, fn, 'sharedassets0.assets', 70), color=m['colors']['_Color'], mode=0)
            else:
                to_standard(m, ref(sf, fn, 'sharedassets0.assets', 70))
        elif kind == 'part':
            to_particle(m, ref(sf, fn, 'sharedassets1.assets', 473), ref(sf, fn, 'sharedassets1.assets', 474))
        elif kind == 'tmp':
            m['shader'] = ref(sf, fn, 'sharedassets0.assets', TMP_PID)
        sf.set_obj(pid_, write_material(m, raw)); changed.append((fn, m['name'], kind))
for c in changed: print('  converted', *c)

# undead palette material uses the same palette
s1 = files['sharedassets1.assets']
raw = s1.obj(103); m = read_material(raw)
pp, sc, of = m['texfull']['_MainTex']; m['texfull']['_MainTex'] = ((s1.ext.index('sharedassets0.assets') + 1, PAL_PID), sc, of)
m['colors']['_Color'] = (TINT * 0.6, TINT * 0.6, TINT * 0.6, 1.0); m['kw'] = ''
s1.set_obj(103, write_material(m, raw))
s0.save('mods/sharedassets0.assets')
for fn, sf in files.items():
    if fn != 'sharedassets0.assets': sf.save('mods/' + fn)
print('patched')
