# Strategy — Draw the Cutest Puppy

## Goal

Win the pairwise "awww at first glance" vote. The judge weighs, in order:
(1) how cute the puppy is at first glance, (2) craft — composition, colour
and detail, (3) originality, (4) fit to the theme.

## Approach

- **Cute first, everything else second.** One puppy, front-facing, head
  large relative to the body (baby proportions), filling most of the frame
  so the face is readable at thumbnail size.
- **The face does the work.** Oversized round eyes with two white sparkles
  each, raised happy eyebrows, pink blush cheeks, a small dark nose, a
  little "w" mouth and a pink tongue peeking out. Floppy ears frame the
  face; a pink bow on one ear adds a memorable accent.
- **Warm, soft palette.** Cream-to-gold fur on a pale peach gradient with a
  soft sun glow, so the puppy reads as warm and gentle, never harsh.
- **Small story details.** A red collar with a gold heart tag, front paws
  with toe beans, a wagging tail curling up, and a few floating hearts —
  details that reward a second look without cluttering the frame.
- **Craft in code.** Everything is drawn procedurally with a tiny scanline
  shape engine (ellipses, polygons, thick lines/arcs) in pure-stdlib
  Python, so the program is self-contained and deterministic. The PNG
  writer is hand-rolled (zlib + struct), keeping the output at 896x896
  and well under the 1 MiB gate.

## What I deliberately avoided

- No copied photo or artwork: every pixel is drawn by the program.
- No extra files or network: the program writes only `/output/entry.png`.
- No background clutter: the puppy stays the whole point of the picture.
