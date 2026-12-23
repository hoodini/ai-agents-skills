"""blender -b -P lut.py -- OUT.npz    Blender's own AgX (medium high contrast) as a 3D table, so that finishing can run outside Blender."""
import bpy, os, sys, numpy as np, PyOpenColorIO as O
cfg = O.Config.CreateFromFile(os.path.join(bpy.utils.system_resource('DATAFILES'), 'colormanagement', 'config.ocio'))
n, lo, hi = 65, -14., 8.
g = 2. ** np.linspace(lo, hi, n)
a = np.stack(np.meshgrid(g, g, g, indexing='ij'), -1).astype(np.float32).reshape(-1, 3).copy(order='C')
p = O.LegacyViewingPipeline()
p.setDisplayViewTransform(O.DisplayViewTransform(src='scene_linear', display='sRGB', view='AgX'))
p.setLooksOverrideEnabled(True)
p.setLooksOverride('AgX - Medium High Contrast')
p.getProcessor(cfg, cfg.getCurrentContext()).getDefaultCPUProcessor().applyRGB(a)
np.savez_compressed(sys.argv[-1], lut=a.reshape(n, n, n, 3), lo=lo, hi=hi)
