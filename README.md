# Orbit

Python 3.12+ and Underpaint Studio with desktop MCP support. No Python dependencies.
Run from this directory. The executable is found on PATH or in
~/projects/goober/zig-out/bin. Use --binary to override it.

```sh
python3 orbit.py --output study
python3 orbit.py --angle 1.1 --depth 6 --pause 0.8
python3 orbit.py --headless --size 800 --pause 0 --output proof
python3 -B -m unittest
```

The default opens a new live MCP window. Keep the terminal open while painting.
On Linux, you can also open a blank Underpaint window, get its ID with
`underpaint sessions`, and run `python3 orbit.py --session ID --output print`.
This replaces the current canvas in that window. Use a fresh window only.
Wait until drawing finishes before editing. A concurrent revision can stop
the render, leaving completed batches in the document. Choose an unused output
stem for each PNG and .underpaint pair.

## Construction

Each circle stores signed curvature b and complex center z in coordinates
(b, bz). The enclosing circle has negative curvature. For four mutually
tangent circles, replacing one by the other solution is linear in both
coordinates. Double the sum of the other three and subtract the original.
Start on both sides of the diameter and omit the inverse step. Each remaining
branch fills a smaller gap, so it can be pruned below a 1.6 pixel radius.

Orbit sends native ellipses and sampled Archimedean spirals in batches of
up to 64 strokes. Underpaint rasterizes, composites and saves them. Each
batch is one undo step. Toggle the numbered raster layers to explore the
recursion, or change the Midnight gradient below them.
