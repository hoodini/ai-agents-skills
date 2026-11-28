# previz_kit.py: what it gives you

Contents: [loading](#loading-and-running) · [setup and light](#setup-and-light) · [building the set](#building-the-set) · [text and signs](#text-and-signs) · [characters](#characters) · [props that appear, move or are held](#props-that-appear-move-or-are-held) · [time helpers](#time-helpers) · [cameras and shots](#cameras-and-shots) · [finish, test, save](#finish-test-save) · [patterns](#patterns) · [pitfalls](#pitfalls)

Units are metres, +Y is north, +Z is up, time is seconds, frames start at 1. `scripts/example_scene.py` uses almost everything below in 100 lines.

## Loading and running

The kit is loaded into the scene script's own namespace, so its functions and yours share globals:

```python
KIT = r"C:\Users\User\.claude\skills\blender-previz\scripts\previz_kit.py"
exec(compile(open(KIT, encoding="utf-8").read(), KIT, "exec"), globals())
```

The scene script is run in Blender through the MCP and leaves its report in `result`:

```python
ns = {}; exec(compile(open(p, encoding="utf-8").read(), p, "exec"), ns)
bpy.app.driver_namespace["PVZ"] = ns       # MCP calls do not share variables: park the namespace here
result = ns["result"]
```

A later MCP call gets it back with `ns = bpy.app.driver_namespace["PVZ"]` and can call `ns["test_frames"](...)`, `ns["where"](...)` and so on. If one call ever takes too long, set `ns = {"DEFER_FINISH": True}` before the exec and call `ns["bake_all"](0, 20)`, `ns["bake_all"](20, None)`, `ns["finish"]()` in separate calls. So far 44 characters over 720 frames bake in under a second.

## Setup and light

| Call | What it does |
|---|---|
| `setup(scene, prefix, seconds=30, fps=24, size=(1080, 1080))` | Creates the scene (or empties it), sets EEVEE, the Standard view transform, the collections `C_SET`, `C_PROPS`, `C_PEOPLE`, `C_CAM`, the materials and fonts. Sets the globals `scn`, `PX`, `FPS`, `NF` (frame count), `H` (seconds per frame). It also switches every Blender window to the new scene. Call it first, once. |
| `sky(strength=0.70)` | Gradient sky that fills the shadows. |
| `sun_light(direction, energy=2.2)` | One sun; `direction` is the way the light travels. Outdoors `(0.33, 0.46, -0.82)`; indoors `(0.08, -0.12, -0.99)`. |
| `sun_from(t, direction)` | The sun switches direction at second `t`. Put it on the cut between two locations. |
| `set_root(name, at)` | An empty one location hangs from. See "two locations" below. |

Materials made by `setup`: `M_PAINT` (colour per face), `M_GLOW` (emission only: light boxes, screens, skylights keep their exact colour whatever the lighting), `M_GLASS`, and the flat inks `M_INK`, `M_GREY`, `M_WHITE`, `M_RED` for text. `paint_mat(name, emit, alpha, rough)` and `flat_mat(name, colour, emit)` make more.

## Building the set

`PB` is a painted mesh builder. Add primitives with a colour each, then turn it into one object. One object for all solid shapes and one for all glowing shapes keeps a scene to a handful of objects.

```python
S = PB()                       # solid, uses M_PAINT
G = PB(M_GLOW)                 # glowing
S.box(x0, x1, y0, y1, z0, z1, colour)
S.cbox(centre, size, colour, M=matrix)          # a box with an optional transform (tilted, rotated)
S.limb(p0, p1, radius, colour, seg=8, r2=None)  # cylinder or cone between two points
S.ell(centre, radii, colour)                    # ellipsoid
S.poly([p0, p1, p2, p3], colour)                # one flat face (ground)
S.frustum(z0, (sx0, sy0), z1, (sx1, sy1), colour)
ob = S.obj("Name", C_SET, parent=None, shadow=True)   # shadow=False for room shells and glass
me = S.mesh("Name")                                   # or just the mesh, to share between objects
```

`tone(colour, k)` darkens or lightens a colour. Ready shapes, each drawn into a `PB` you pass:

| Shape | Parameters |
|---|---|
| `tower(P, x0, x1, y0, y1, h, colour, sides=('S',), glass=False)` | a block with window rows on the listed sides (`'S'`, `'N'`, `'E'`, `'W'`); `glass=True` for a curtain wall |
| `tree(P, x, y, h=7.0, r=2.4, planter=True)` | street tree; `h` height, `r` crown radius |
| `potted_tree(P, x, y)` | indoor tree in a round planter, about 4.5 m |
| `table(P, cx, cy, sx, sy, h=0.92, col=oak)` | slab table on panel legs |
| `street_lamp(P, x, y, h=7.0, arm=(0, -1.6))` | post, arm (its horizontal offset) and a round lantern |

`vehicle(name, colour, L=4.7, W=1.85, taxi=False, bus=False, parent=None)` returns its own object with +X forward; turn it with `ob.rotation_euler.z` and drive it with `move`. Anything else (a low white Bauhaus block, road markings, a kiosk) is a few `box` calls: see the example scripts.

Give a room shell (floor, walls, ceiling) `shadow=False`. The sun then passes through the ceiling and reads as store light, while furniture and people still cast shadows.

## Text and signs

```python
sign_board("Menu", [("COFFEE", 2.0), "open all night"], centre=(0, 2, 3.5), width=3.2, height=0.8, face='S')
```

A white light box with centred lines. `face` is the side it is read from: `'S'` means a viewer who stands south of it and looks north. `(text, weight)` makes a line taller. `both=True` writes the back too (hanging signs).

For anything else use `text(name, body, width, max_h, loc, rot, material, collection, parent, font=None)`: the text is scaled to fit `width` and `max_h`. `rot` is one of `FACE_S`, `FACE_N`, `FACE_W`, `FACE_E`, `FACE_UP`. Put the text 3 to 4 cm in front of its panel. `F_BOLD` is the default font, `F_HAND` a handwriting font. `wrapped_text(name, body, size, font, radius, z0, azimuth, material, collection, parent)` bends text around a cylinder (a name on a cup).

Texts are sized by `fit_texts()`, which `finish()` calls. Text objects cast no shadow.

## Characters

A character is a look plus a function of time.

```python
def hero(t):
    P = {'pos': (0.3, -9.0 + 2.2 * t), 'psi': 0.0}
    P['handR'] = (Vector((0.35, 1.42, 1.13)), ramp(t, 5.0, 5.9))
    return P

HERO = add_char("Hero", LOOK_HERO, hero, parent=None, phase0=0.0)
```

`add_char` returns a dict of the dummy's parts: `root`, `pel`, `tor`, `head`, `uaL`, `uaR` (upper arms), `faL`, `faR` (forearms), `thL`, `thR`, `shL`, `shR`. The dummy stands about 1.9 m tall with its eyes at about 1.78 m (the head part's origin, the base of the neck, is at 1.64 m); `scale` changes that.

Looks: `LOOK_HERO` is Yuval as a block-out (black t-shirt with logo blocks, jeans, white shoes, kippah, stubble, grey temples). `look(id, top, low, shoe, hair, skin, **flags)` makes a specific one; flags are `short`, `long`, `beard`, `stubble`, `temples`, `logo`, `lanyard`, `hat='cap'|'kippah'`. `random_look()` gives a varied passer-by.

Pose keys the function may return (`CHAR_NOTE` in the kit repeats this):

| Key | Meaning |
|---|---|
| `pos` (x, y[, z]) | Where the feet are, in the parent's space. Required. The walk cycle is driven by the distance moved, so feet do not slide. |
| `psi` | Heading in radians, 0 faces +Y, positive turns left. Leave it out and the body turns to face where it walks. `psi_of((dx, dy))` gives the heading for a direction. |
| `armL`, `armR` | `(upper arm rx, upper arm ry, elbow bend, weight)`: a pose by angles. rx swings the arm forward (positive) or back; ry raises it sideways, negative for the right arm and positive for the left (∓2.3 rad throws both arms up in a V, ∓2.65 is almost straight up). Hands resting on a table in front: about `(0.55, 0, 1.15, 1)`. |
| `handL`, `handR` | `(Vector target, weight)`: two-bone IK puts the hand there. The target is in the parent's space. Reach is 0.6 m from the shoulder; beyond that the arm stretches toward it and stops. |
| `look` | `(Vector target, weight)`: the head turns to it (limited to about 77° sideways, 52° up or down). |
| `head_yaw`, `head_pitch` | Extra head rotation, radians. |
| `lean`, `tor_rz` | Torso leans forward; torso twists. |
| `crouch`, `jump`, `kneel` | 0..1 crouch, metres off the ground, 0..1 down on both knees. |

A weight ramps a pose in and out: `ramp(t, 5.0, 5.9)` goes 0 to 1 between those times, `bump(t, a, b, c, d)` goes up between a and b and down between c and d.

A jump of more than 0.5 m between two frames is treated as a cut: the character does not turn or stride through it. That is how one function can place the hero in different spots in different shots.

`bake_all()` writes every character's animation. Nothing moves until it has run.

## Props that appear, move or are held

```python
show(cup_ob, lambda t: t >= 4.6)                       # visible only when the test is true
move(taxi, lambda t: (-20 + 8 * t, -22.0, 0.0))        # location from a function of time
animate(flash.data, "energy", lambda t: 6.0 if abs(t - 16.05) < 0.07 else 0.0)
fly = arc(p_release, p_catch, 7.0, 8.1)                # a thrown thing: a real parabola between two points
move(ball_free, fly)                                   # fly(t) also serves as a camera or look target
```

A held prop is an object parented to a forearm, placed at the hand: `ob.parent = HERO['faR']; ob.location = (0, 0.035, -0.37)`. To hand a prop over, or put it down, make two copies (one in the hand, one on the table) and `show` each for its part of the film, switching on a cut.

A throw from hand to hand, inside one shot, takes three copies: one on the thrower's forearm (shown until the release), one free and moved along `arc(...)` (shown during the flight), one on the catcher's forearm (shown from the catch). Take the two end points from `where()` so the arc starts and ends where the hands really are.

`where(ob, frames, root=None)` returns where an object really is after the bake. Use it when a camera or an arc must line up with something a dummy carries. It needs the characters baked, so a script that uses it calls `bake_all()` at that point, in the middle of the script; calling `bake_all()` again at the end is fine.

## Time helpers

`snap(t)` moves a time to the nearest frame boundary. **Wrap every cut time in it** (`T2, T3 = snap(3.2), snap(5.6)`): otherwise a character or prop that switches on `t >= T3` can change one frame after the camera has cut. `smooth(x)` eases 0..1. `ramp(t, a, b)`, `bump(t, a, b, c, d)` as above. `skey([(t0, v0), (t1, v1), ...], t)` is an eased value track; the values may be numbers or Vectors. `trap(u, a, b)` is 0..1 travel with an ease-in over fraction `a` and an ease-out over `b` (a walk that starts and stops; `b=0` keeps moving at the end, for a move that continues across a cut). `Path([(t, (x, y, z)), ...])` is a smooth spline through timed points, called as `P(t)`. `fr(t)` is the frame for a time.

## Cameras and shots

A camera is a function of time. A shot says from when it is live.

```python
def cam2(t):
    return position, target, lens_mm            # optionally , up_vector  and  , clip_start

shot("2", 4.5, cam2, root=STORE, clip=0.1, subject=HERO)
```

The shot runs until the next shot starts. Positions are in the space of `root`. `up` defaults to +Z; give it when the camera looks straight down or up (the default has no answer there) and for roll: `rolled(target - position, Z, angle)` tips the horizon. `clip` is the near clip plane: 0.02 for macro shots, and it can be returned per frame as the fifth item (a camera that starts above a ceiling).

`finish()` builds one camera per shot, bound to a timeline marker, so Blender cuts by itself in the viewport and in a render.

## Finish, test, save

- `finish()` fits the texts, bakes the sun switches and the cameras, and returns a report: per shot the frame range, `subject_in_frame` (frames on which a point at the subject's head is inside the frame; it knows nothing about what blocks the view or how the subject is cropped, and it means nothing for a subject in another location than the camera) and the nearest and farthest distance to it. It can be called again after the shot list changed.
- `test_frames(out_dir, frames=None, pct=50)` renders stills, four per shot by default, and returns the paths.
- `save_blend(path)` writes the previz scene, and only it, to its own .blend for the headless render. The open file is neither saved nor renamed.

End every scene script like the example does, so another cut can reuse it:

```python
if globals().get("DEFER_FINISH"):
    result = {"scene": scn.name, "deferred": True}
else:
    bake_all()
    result = finish()
```

## Patterns

**Two locations in one film.** Build each around its own origin under its own root, far apart, and switch the sun on the cut:

```python
STREET = set_root("Street")
STORE = set_root("Store", (600, 0, 0))
shell.obj("Store_Shell", C_SET, STORE, shadow=False)
add_char("Hero_street", LOOK_HERO, hero_street, parent=STREET)
add_char("Hero_store", LOOK_HERO, hero_store, parent=STORE)     # the same man, one dummy per location
sun_light((0.33, 0.46, -0.82)); sun_from(4.5, (0.08, -0.12, -0.99))
shot("1", 0.0, cam1, root=STREET); shot("2", 4.5, cam2, root=STORE)
```

Each dummy simply stands somewhere harmless while the film is in the other location.

**A crowd.** One function factory and a loop; vary `scale` (0.93 to 1.04), `phase0` and the looks. People who watch something: hands on a table (`'handle'`), filming over heads (an arm straight up with a phone), or just looking. See `shopper()` in `examples/build_previz_apple_store.py`.

**People leaving on cue.** Give each a `Path` from their spot to the exit that starts at their own leave time; before it they stand, after it they follow the path. A bag is a prop on the forearm shown from the leave time.

**One shot per action beat.** Write the hero's function as `if t < T3: ... elif t < T4: ...` with one branch per shot. Position, props and pose can jump at the cut points.

## Pitfalls

- IK targets and `look` targets are in the parent's space, like `pos`. A world-space target on a character under a far-away root points nowhere.
- A hand target out of reach does not fail, it stops short. Move the character closer or measure with `where`.
- Text needs `fit_texts()` before its size means anything; `finish()` does it.
- Emissive panels are flat white to the camera whatever the light. Do not use them for things that should show shading.
- A near-vertical sun indoors still throws the hero's shadow onto a table he bends over. If it covers a prop, lean him less or move the prop.
- The kit removes leftovers by name prefix. Two previz scenes in one file need two different prefixes.
- Do not save with `bpy.ops.wm.save_as_mainfile`: it renames the open session to the new file and writes every scene in it. `save_blend` exists to avoid both.
- Pass output paths to `blender -o` with a folder in them (`//frames_x/f####`). Git Bash rewrites an argument like `//name_####` and the frames land nowhere.
