# Camera language: what to shoot, and how to build it

A camera here is a function `cam(t) -> (position, target, lens_mm[, up[, clip_start]])`. Every move below is that function with a different idea in it. The worked versions are in `examples/build_previz_apple_store.py` (cut A: classic coverage) and `examples/cameras_apple_store_alt.py` (cut B: the same scene on the vertical axis, with roll and point of view).

## Start from one idea per cut

A cut reads as directed when its shots share a principle. Cut A of the Apple Store film moved the camera sideways: a crane, a pull-back, an orbit. Cut B was built on falling and tipping: the camera drops out of the sky into the store, the frame rocks like a pair of scales while the hero weighs two phones, capsizes when he hears "sold out", and ends on a dolly zoom. Pick the idea first, then the shots.

Ask of each shot: what must the viewer understand here, and what is the least expected place to stand that still shows it? Then check that the next shot is not from nearly the same place.

## Rules that kept paying off

- **Cut on the jump.** Where the action is not continuous (a new place, a prop that swaps hands, a character who moved), there must be a cut. Other cuts are yours to place.
- **Change the angle by 30° or more** between neighbouring shots, or change the size a lot. Two frontal shots in a row look like a mistake.
- **Shots of 2 seconds or more.** Models hit cut points within about 0.2 s; very short shots smear.
- **Keep lettering inside the middle 89%** of a 1:1 frame, and let a sign that must be read fill about 80% of the width for at least 1.5 s.
- **Motion that continues across a cut** (a fall, a push) should still be moving on the last frame: use `trap(u, a, 0.0)` so it does not ease to a stop.
- **Look at stills.** A composition worked out on paper is wrong about half the time: something blocks the lens, the subject is tiny, the table fills the frame.
- **Check the speed of every turn, in numbers.** Stills cannot show it. Print the camera's heading and pitch per frame around each change of view: a tilt of 45 degrees in a third of a second looked fine in stills and came back from the video model as a cut in the middle of a shot that had to be continuous. Spread a change of view over a second or more unless a whip is the point.

## The moves

### Classic coverage

| Move | Recipe |
|---|---|
| Crane down onto the subject | `Path` from high and far to low behind the subject; target leads the subject by a few metres. |
| Lead and pull back | Camera in front of a walking subject, moving the same way but faster and rising: the world opens up behind him. |
| Orbit | `cp = centre + R * (sin(a), cos(a), 0)` with `a` from 0 to ∓2π and R shrinking; ends on a close-up. Video models tend to keep a face to the lens and spin the background instead: in the prompt, write the orbit beat by beat with times ("10.2 to 11s: directly behind him, we see the back of his head") and add a reference still of the back view. |
| Low across a table | Camera a few centimetres above the surface behind a foreground prop; the subject beyond it. Good for "the object and the person who wants it". |
| Whip pan | Lerp the target from A to B over about 0.5 s with `ramp`; widen then tighten the lens across it. |
| Crane up and away | The last shot of a film: start as a two-shot, lift and pull back to show the whole space. |

### Top shots

Looking straight down, the default up vector has no answer: pass one. `Vector((sin(r), cos(r), 0))` puts north at the top for r = 0 and rolls the frame as r changes.

- **Corkscrew descent.** Start very high over the location, fall with `trap(t / T, 0.3, 0.0)`, and unwind 180° to 270° of roll on the way down. From 80 m a city reads as a map: towers lean in from the frame edges, traffic crosses.
- **Plan view of a room.** A camera above the ceiling with the near clip set just below it shows the room as a floor plan: `clip_start = camera_z - (ceiling_z - 0.04)`, returned per frame, and back to 0.05 once the camera is under the ceiling. Look straight down for as long as it is above the ceiling, or slivers of ceiling show at the edges.
- **Top shot that lands as an eye-level shot.** The view tips from down to horizontal in one plane. Use one constant up vector that lies in that plane, halfway between the two ends: for a camera that ends looking north, `Vector((0, 1, 1)).normalized()`. North stays at the top throughout and nothing flips.

### Roll

`rolled(target - position, Z, angle)` as the fourth return value.

- **The frame as a balance.** Drive the roll with the same oscillation as the action (the hands weighing two things): `roll = -radians(13) * k`. Negative when the frame-left side goes up. Fade it out as the camera closes in, and let it settle to level on the decision.
- **Capsize.** A slow half roll, `pi * smooth((u - 1.2) / 1.7)`, when the bad news lands. The subject ends upside down; cut out of it to an upright shot.
- **Dutch angle.** A fixed 10° to 20° for unease.

### Point of view

- **First person.** Camera at the eyes: head centre plus 0.17 m along the view direction, so the dummy's own head is behind the lens; near clip 0.05. Lens 24 to 30 mm. The arms come into frame by themselves. Looking steeply down, use an up vector that leans north, `Vector((0, 1, 0.6)).normalized()`, and blend it to +Z when the view comes up: `up_down.lerp(Z, w)`.
- **A glance and a double take.** Move the target with `skey` between the things he looks at, faster than the hands, by about half the distance (eyes move less than a finger).
- **An object's view.** Put the camera where the object is (a cup looking at the man who photographs it).

### Lens work

- **Crash zoom.** After a whip lands, `lens = a + (b - a) * ramp(v, 1.05, 1.5)`: under half a second.
- **Dolly zoom.** The camera backs away while the lens tightens so the subject stays the same size: `lens = 18 * D / k`, where D is the distance and k half the frame width you want at the subject, in metres. What is behind the subject grows. To end with two things in frame that stand to either side behind him, work back from the end: `k = (half-width needed at their plane) * D_end / (D_end + their distance behind him)`. The subject will be small; that suits a last image.
- **Macro.** Near clip 0.02, lens 40 to 50, camera 25 cm from the thing. Handwriting on a cup fills a third of the frame.

### Lining the camera up with a prop

For a prop held against a light (a phone raised into a skylight), put camera, prop and light on one line: `cp = prop - (light - prop) * ((prop.z - cam_z) / (light.z - prop.z))`. Take the prop's real position from `where(...)`, not from the IK target.

### One shot across two locations (a hidden cut)

A drone that follows a man from the sky, through a door, down a staircase and into a room, when the street and the room are two sets far apart. Worked example: `examples/cameras_apple_store_cutC.py` with the `OPEN_STAIRWELL` and `STAIR_SPEC` options of `examples/build_previz_apple_store.py`.

- **Build the passage in both sets, identically.** The stairwell in the street set holds the room's own staircase, tread for tread, at the same angles. Whatever fills the frame at the join must be the same geometry in the same place.
- **Write one camera path and one walking path**, in the first set's coordinates. In the second set they are the same paths plus a fixed offset. Two shots use them, one per set.
- **Cut where the surroundings change anyway**: on the frame the camera drops below the room's ceiling. Compute that time from the path and snap it to a frame.
- **Match the light at the join.** Ground that covers the passage must not shade it (give the slab its own object with `shadow=False`), and a floor seen far below should be a light box in the colour the real floor has on screen. A change in brightness reads as a cut even when the geometry matches.
- **Let him lead.** The man goes through the door a few metres ahead of the drone, so he is in frame the whole way, and jogs the stairs: a real walking pace down a 6 m spiral takes longer than the shot can afford.
- **Budget the time.** This shot took 15 of 30 seconds. The later shots were re-timed with one time-warp function wrapped around every character and camera function (`TW(t)` in the example), not by rewriting them.

### Getting to the front of a subject without a cut

In a shot he asked to be continuous, a cut to the reverse angle is a failure, however well it matches: he rejected a previz for exactly that and asked for the camera to "fly forward fast and turn 180 degrees so we see him approaching". The move, as built in the same example:

- **Overtake.** From behind the subject the camera accelerates over his head (half a metre above it) and on down his path. He drops out of the bottom of the frame.
- **Race ahead**, two or three times his speed, to where the next beat needs the camera.
- **Turn by heading, not by target.** Sliding a look-at point from ahead to behind passes through the camera and flips the picture. Interpolate the heading angle instead, from the direction it was looking to the direction of the subject, and pick the side to turn through: it decides what the turn sweeps past (a sign that must not be read yet should be on the other side).
- **Settle on the next composition** and carry on with that shot's own move. Add the following keys of that move to the same path so the camera arrives with the right speed.
- **Use the blind moment.** While the subject is out of frame, between the overtake and the end of the turn, anything a cut used to hide can change: props in his hands, a jump in the blocking. Here he is empty-handed when the drone passes him and has a phone in each hand when it faces him, a second later.
- **Keep him moving through it.** He walks the whole time, and the action of the next beat starts while he is still approaching; hand targets are written relative to where he is, not to where he will stop.

## Things that did not work

- A camera on the floor at the characters' feet looking almost straight up: bodies foreshorten into unreadable shapes and the nearest furniture fills the frame.
- A dirty over-the-shoulder from 2.5 m with a wide lens: the foreground back dominates and the subject is tiny.
- A foreground object that hides the action behind it. Pan a few degrees so the prop sits off-centre and the action shows beside it.
