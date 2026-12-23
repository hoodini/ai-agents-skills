# From film to game

This part is a plan built on known limits, not a finished build. Nothing here has been shipped from this skill yet; say so until it has.

## What carries over

A film frame may take seconds. A game at 60 frames a second has 16.7 milliseconds. So:

| Carries over | Changes | Does not carry over |
|---|---|---|
| builders for the hero, buildings, trees, terrain | fewer polygons, two or three levels of detail | Cycles path tracing |
| colours, proportions, layout, scale | procedural shaders baked to textures | per-frame NumPy posing of every vertex |
| wing, gait and swim formulas | the same formulas in a vertex shader or on bones | volumetric clouds, thousands of light bounces |
| sound recipes | WebAudio nodes, or short files rendered from `audio.py` | finishing that needs the whole frame offline |

## Which engine

- **Three.js** (default): a link in a browser, phone included. Right for a flight game, a runner, an explorable scene.
- **Godot**: a free desktop or mobile game with menus, saves and physics.
- **Unity**: for the app stores.
- **Unreal**: when picture quality matters more than size and build time.

## Order of work

1. A grey-box: a box flying over a plane, with the real controls. *Check: it is fun with no art.* If it is not, art will not save it.
2. Controls for flight: pitch and bank from the mouse, keys or a tilt; bank turns the bird; diving gains speed, climbing spends it; a flap gives a push. The camera follows on a spring.
3. A goal and a loop of 30 to 60 seconds: rings, thermals, a race against sunset, fruit to collect.
4. Export the hero from Blender as glTF with bones or shape keys: under 30,000 triangles, textures of 2K at most.
5. The world in tiles around the player, instanced, with fog hiding the edge. Fog is also the cheapest way to get the film's depth.
6. Light: one shadow-casting sun, a sky image rendered from the film's own Blender sky, tone mapping AgX.
7. Measure on a real phone. Targets: 60 fps on a desktop, 30 or more on a phone, under 200 draw calls, under 20 MB to load.

## Logan's flight game

The film's track, wings and cities are the starting point: the player flies the film's route. Honolulu is the tutorial, the cloud crossing is the speed level, Manhattan is the obstacle course.
