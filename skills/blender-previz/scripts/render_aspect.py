# Re-render a saved previz at another aspect ratio without rebuilding it or touching the saved file.
# A 1:1 previz re-framed for 16:9 or 9:16 usually needs a shorter lens (factor 0.6 to 0.75) so heads, raised
# arms and wide props stay in frame; check stills first, then render the range.
#
# Run headless:
#   blender -b previz/x_previz.blend --python render_aspect.py -- '<json>'
# json keys:
#   scene           scene name
#   w, h            output size in pixels
#   pct             resolution percentage (default 100)
#   lens            {"1": 0.7, "*": 0.75} focal-length factor per shot name ("*" = every other shot)
#   shift_x/shift_y {"3": 0.05} lens shift per shot (fraction of the larger frame side)
#   frames          [n, ...] stills to render, or
#   range           [first, last] to render as an animation
#   out             output path prefix; "####" is replaced by the frame number
#   save_as         optional path: save a copy of the adjusted scene there
import bpy, sys, json, os

cfg = json.loads(sys.argv[sys.argv.index("--") + 1])
scn = bpy.data.scenes[cfg["scene"]]
scn.render.resolution_x = cfg["w"]
scn.render.resolution_y = cfg["h"]
scn.render.resolution_percentage = cfg.get("pct", 100)
scn.render.image_settings.file_format = 'JPEG'
scn.render.image_settings.quality = 95
scn.render.use_file_extension = True


def lens_curve(cd):
    ad = cd.animation_data
    act = ad.action
    try:
        fcs = act.layers[0].strips[0].channelbag(ad.action_slot).fcurves
    except Exception:
        fcs = act.fcurves
    return fcs.find("lens")


def pick(table, name, default):
    return table.get(name, table.get("*", default))


for mk in scn.timeline_markers:
    if mk.camera is None:
        continue
    name = mk.name[len("Shot_"):] if mk.name.startswith("Shot_") else mk.name
    cd = mk.camera.data
    k = pick(cfg.get("lens", {}), name, 1.0)
    if k != 1.0:
        fc = lens_curve(cd)
        n = len(fc.keyframe_points)
        co = [0.0] * (2 * n)
        fc.keyframe_points.foreach_get("co", co)
        co[1::2] = [v * k for v in co[1::2]]
        fc.keyframe_points.foreach_set("co", co)
        fc.update()
    cd.shift_x = pick(cfg.get("shift_x", {}), name, 0.0)
    cd.shift_y = pick(cfg.get("shift_y", {}), name, 0.0)

if cfg.get("save_as"):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(cfg["save_as"]), copy=True)

out = os.path.abspath(cfg["out"])
os.makedirs(os.path.dirname(out), exist_ok=True)
if "frames" in cfg:
    for f in cfg["frames"]:
        scn.frame_set(f)
        scn.render.filepath = out.replace("####", "%04d" % f)
        bpy.ops.render.render(write_still=True, scene=scn.name)
else:
    scn.frame_start, scn.frame_end = cfg["range"]
    scn.render.filepath = out
    bpy.ops.render.render(animation=True, scene=scn.name)
print("RENDER_DONE")
