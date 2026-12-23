# Lessons already paid for

Each line cost at least one failed render. From rebuilding the squirrel film and making Logan View, December 2026, Windows, RTX 4090, Blender 5.1.

## Picture

- **Render the hero as its own layer.** Haze is computed from distance; where a near wing blurs over a far sky the distances average, and the edge gets a bright halo. World pass without the hero, hero pass over an alpha, haze only on the world.
- **Volumes scatter the distance channel into speckles.** Take distance from a second cheap pass with the smoke hidden.
- **Volumetric clouds are the slowest thing in the film.** Render them at half size with few samples, and the sharp hero at full size on top.
- **Stars drawn in the shader turn into worms in the denoiser.** Draw points after denoising. The same goes for anything smaller than two pixels.
- **An unseen body still casts shadows.** The hero's own head, hidden from the camera, made the beak black. Hide it in the hero pass.
- **Light linking also needs a blocker collection**, or a wall you cannot see stops the lamp.
- **Small apertures for creature eyes.** At 40 cm even f/7 softens a wing. Use f/14 and above in flight.
- **Sun reflections on a near blurred object become glowing balls.** Raise roughness and cut specular on it.
- **A sun exactly along a street** lights the road, the cars and one row of façades. Three degrees off and the whole street is dark.
- **Lit windows:** under 15 % of them, dim, with uneven interiors. Bright flat rectangles look like stickers.
- **Backlit clouds made of meshes go dark blue.** Give them a little emission and translucency, and no loose spheres.
- **Regular Voronoi foam looks like a net.** Warp it strongly and break it up with a second noise.
- **City ground from above looks like rubble** without dense trees; 40,000 instances cost almost nothing.
- **Exposure is per shot**, keyed in stops in `flight.py`, and applied before the tone curve.
- Film grain: half of what looks right on a small preview.

## Motion

- **Heading from velocity breaks where the body crouches backwards.** Hold the aim until it has really moved, and wrap angles to ±180° before smoothing, or the head spins a full turn.
- **Birds keep the head level.** Give the head a third of the body's bank and let the wings do the rest. The same trick calms any first-person camera.
- **Real speed looks real.** A macaw at 100 m/s was a smear; at 30 to 50 m/s with a shutter of 0.30 every detail survives.
- **One take needs hidden joins.** Hide the change of world in cloud; a blink reads as a cut.
- **Hide seams in cloud.** Inside a white-out keep the displayed colour constant: divide it by each side's exposure.
- For a mirror moment fly within a metre of the glass, turn the head past 80°, and lift the wing out of the line of sight.
- When looking down at feet, move the eye forward and look almost straight down, or the beak or chest covers them.

## Realism, from the director's review ("not good enough, more realistic")

- Flat windows were the first thing that gave the city away; rooms, blinds and uneven panes fixed it.
- Put the sun in the frame, low, with leaves between it and the eye. Front light looks like a model.
- Keep the grade neutral. All-orange reads as computer graphics.
- A camera that is wider than about 116 degrees bends towers and reads as an action camera.
- Near leaves in front of a finished cloud need the pixel's share of sky, or their edges turn jagged.
- Lettering on geometry: render it, crop it, read it. The sail's name was mirrored twice before this rule.

## Blender and Windows

- `--factory-startup --python-exit-code 1` always: no dependence on the user's settings, and errors stop the script.
- Pick the GPU backend by trying OPTIX, CUDA, METAL, HIP, ONEAPI. Never hard-code one.
- NumPy booleans are refused by Blender properties: wrap them in `bool()`.
- In a tube or lathe that will be voxel-remeshed, close the ends, or the part disappears.
- A shell command over roughly 30,000 characters is refused on Windows. Write files with the file tool.
- Never edit `src/` while `make.sh` runs: every shot starts a new Blender that reads it.
- Never delete old previews; give each round its own folder name.
- Cycles took 3 to 8 s a frame for the squirrel film, 5 to 17 s for full-size test frames of the city and beach. Measure before promising a time.
