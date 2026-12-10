# The teahouse remake (shared brief for every remake agent)

The user: "Make the tea house better, remake it: keep the old art style but more bold and clear shapes and 3D stuff,
absolutely detailed to the max; make it feel hand painted, hand made and run down; and the outside and foliage
outside, the green field regions too, the lakes, mountains etc." Then: "Not double [resolution], keep it the same,
just more detailed."

Resolution: THE SAME as the pack. 640x360 per room (shown at 3x); the four rooms side by side make a 2560x360
strip; the window view's layers tile every 1280 px and are 360 tall; all coordinates as in teahouse-assets/scene.json.
Never resize art: draw everything natively at this density. No scaling of old art, no smoothing.

Style: keep the old art style - the same palette ramps (pixel.RAMPS), the same cosy, run-down Japanese teahouse,
the same rooms, props, layout, sizes and design language - but:
- bolder, clearer shapes: strong silhouettes, clear value separation between near and far planes, a clean
  selective outline round every object (ash_palette.selout - a darker shade of the touching colour, softer on the
  lit top-left; leave a 1 px transparent margin) and crisp edge lines where planes meet;
- 3D volume: forms modelled by the light from the upper left - bevels on board edges, round things shaded as
  cylinders/spheres, cast shadows and contact shadows, ambient occlusion in corners and under overhangs;
- detailed to the max at this pixel size: every pixel placed with intent - wood grain, joints, nails, chips,
  stains, peeling lacquer, cracked plaster, moss, cobwebs, dust, frayed cloth, worn paths;
- hand painted and hand made: tone clusters with intent (3-6 tones per material), no per-pixel random noise, no
  dither soup (ordered dither only on big soft gradients), despeckle (ash_palette.despeckle) stray pixels;
- run down: sagging, patched, repaired, mismatched replacement boards, but still loved and cosy.

Code: do NOT edit the existing generator modules (the current pack must keep building) except where your brief
says. Create your own modules named remake_*.py (copy and adapt code from the old ones), importing the shared
helpers (pixel, shapes, shade, objects, woodgrain, moss, weather, ash_palette ...) read-only. If a helper needs a
change, copy it into your module. Other agents work in parallel on other parts; only write your own modules/folders.

Output: everything under teahouse-assets/remake/. Your scene data goes in remake/parts/<your part>.json in the
same format as teahouse-assets/scene.json's records (same coordinates), so the lead can merge them into
remake/scene.json. Sheets: frames left to right in one row for props (like the pack), wrapping into rows of at most
4096 px for big layers; frame 0 as its own png; a JSON record per sprite (name, frames, fps, w, h, sheet_cols,
x, y, layer ...). Also a 3x nearest copy of each prop in remake/props_3x/ like the pack.

Checking: render old vs new side by side at 3x and LOOK (Read the PNGs, crop to details too); iterate at least
three times per piece until it is clearly better: bolder, clearer, more detailed, more hand made. The user is
extremely picky and rejects anything that looks generated ("AI slop").
