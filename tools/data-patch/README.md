# Game data patch

`Build/webglboii.data.unityweb` was rebuilt from extracted assets. In that
rebuild most custom shaders became empty placeholders and some references were
lost, which caused:

- **Blurry in-game text**: the TextMeshPro font material pointed at Unity's
  plain `GUI/Text Shader`, which draws the raw signed-distance-field atlas.
- **Gray trees/models**: the shared `DefaultPalette` material lost its
  `colour_palette` texture.
- **White balloons, flat towers, opaque particle squares**: their shaders were
  placeholders that output solid white / unlit texture.

These scripts patch the data file in place:

1. `unbundle.py` – extract the UnityFS bundle inside the `.data.unityweb`.
2. `patch.py` – edit the serialized asset files:
   - add `colour_palette` (and the compiled `TextMeshPro/Distance Field`
     shader) taken from the older AVHPort build in git history
     (`git show 3a4b319^:gn-math/apesvshelium/Build/AVHPort.data.unityweb.part{1,2,3}`),
   - point the palette materials and the font materials at them,
   - move materials that use placeholder shaders onto real ones (`convert.py`).
3. `repack.py` – rebuild the bundle (LZ4 via `lz4c.c`) and the `.data.unityweb`.

`run.js` is the headless-Chromium harness used to check the result
(`DATA=<file> node run.js "" 60000 shot.png "x,y,waitMs,shot.png;..."`).

Rough usage (from a scratch directory containing these scripts):

```sh
gcc -O2 -o lz4c lz4c.c
python3 unbundle.py <original webglboii.data.unityweb> out 6913678 63557827
python3 unbundle.py AVHPort.data.unityweb avhout 6997594 52326504
python3 patch.py
python3 repack.py <original webglboii.data.unityweb> mods webglboii.data.unityweb
```

The offsets passed to `unbundle.py` are where `data.unity3d` sits inside each
`.data.unityweb` container. Note `patch.py` must start from the *original*
(unpatched) data file.
