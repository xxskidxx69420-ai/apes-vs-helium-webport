# Moves materials off the placeholder ("dummy") shaders in the webglboii build onto real compiled shaders.
from sfedit import read_material, write_material
ZERO = ((0, 0), (1.0, 1.0), (0.0, 0.0))
KEEP_STD_KW = ('_EMISSION', '_NORMALMAP', '_ALPHATEST_ON', '_ALPHABLEND_ON', '_ALPHAPREMULTIPLY_ON', '_SPECULARHIGHLIGHTS_OFF')

def _tex(m, *names):
    for n in names:
        t = m['texfull'].get(n)
        if t and t[0] != (0, 0): return t
    return None

def to_standard(m, std_pptr, color=None, albedo=None, normal=None, mode=None):
    """Rewrite material dict m in place to use the built-in Standard shader."""
    tf = m['texfull']
    a = albedo or _tex(m, '_BaseMap', '_MainTex', '_AlbedoTex')
    n = normal or _tex(m, '_BumpMap', '_NormalTex')
    tf['_MainTex'] = a or tf.get('_MainTex', ZERO)
    if n: tf['_BumpMap'] = n
    c = color or m['colors'].get('_BaseColor') or m['colors'].get('_Color') or (1, 1, 1, 1)
    m['colors']['_Color'] = tuple(c)
    f = m['floats']
    if mode is None:
        mode = 0
        if f.get('_Surface', 0) == 1 or '_ALPHAPREMULTIPLY_ON' in m['kw'] or '_ALPHABLEND_ON' in m['kw'] and m['rq'] >= 2900:
            mode = 3 if '_ALPHAPREMULTIPLY_ON' in m['kw'] else 2
        elif f.get('_AlphaClip', 0) == 1 or '_ALPHATEST_ON' in m['kw']:
            mode = 1
    kws = [k for k in m['kw'].split() if k in ('_EMISSION', '_SPECULARHIGHLIGHTS_OFF')]
    if n: kws.append('_NORMALMAP')
    if mode == 0:
        f.update(_Mode=0.0, _SrcBlend=1.0, _DstBlend=0.0, _ZWrite=1.0); m['rq'] = -1; m['tags'] = {}
    elif mode == 1:
        f.update(_Mode=1.0, _SrcBlend=1.0, _DstBlend=0.0, _ZWrite=1.0); kws.append('_ALPHATEST_ON'); m['rq'] = 2450; m['tags'] = {'RenderType': 'TransparentCutout'}
    elif mode == 2:
        f.update(_Mode=2.0, _SrcBlend=5.0, _DstBlend=10.0, _ZWrite=0.0); kws.append('_ALPHABLEND_ON'); m['rq'] = 3000; m['tags'] = {'RenderType': 'Transparent'}
    else:
        f.update(_Mode=3.0, _SrcBlend=1.0, _DstBlend=10.0, _ZWrite=0.0); kws.append('_ALPHAPREMULTIPLY_ON'); m['rq'] = 3000; m['tags'] = {'RenderType': 'Transparent'}
    gl = f.get('_Smoothness', f.get('_Glossiness', 0.3))
    if gl > 1: gl = 0.5
    f['_Glossiness'] = gl
    f.setdefault('_Metallic', 0.0); f.setdefault('_BumpScale', 1.0); f.setdefault('_Cutoff', 0.5)
    if '_EMISSION' in kws:
        m['colors'].setdefault('_EmissionColor', (0, 0, 0, 1))
    m['kw'] = ' '.join(sorted(set(kws)))
    m['shader'] = std_pptr
    return m

def to_particle(m, add_pptr, blend_pptr):
    name = m['name'].lower()
    additive = any(k in name for k in ('add', 'glow', 'wfx', 'spark', 'flash', 'fire'))
    if ' ab' in name or name.endswith('ab'): additive = False
    m['shader'] = add_pptr if additive else blend_pptr
    m['kw'] = ''
    m['rq'] = -1
    return m
