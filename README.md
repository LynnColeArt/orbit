# Orbit

**A proof of concept for driving a live graphics application over MCP.**

Orbit computes an Apollonian circle packing in Python. It opens a single
Model Context Protocol session over stdio and sends drawing commands to
Underpaint Studio. Watch the packing grow in the desktop window, then
toggle individual generations or edit the gradient in the same document.

![Underpaint Studio drawing gold and turquoise spirals as Orbit adds nine layers over MCP](examples/Orbit-live.gif)

*Recorded in real time over MCP. Each new layer holds one generation of circles.*
[View the full-resolution PNG](examples/Orbit.png)

The [editable project](examples/Orbit.underpaint) contains 735 circles across
nine raster layers above an editable gradient. The project is a ZIP archive.
You can inspect the recorded edits without installing the renderer.

```sh
unzip -p examples/Orbit.underpaint underpaint/mcp-log-v1.jsonl | head
```

## Try it

The geometry and tests run on Python 3.12+ with only the standard library.
Rendering requires a separate MCP-enabled build of Underpaint Studio,
which is currently private. No renderer is bundled.

```sh
git clone https://github.com/LynnColeArt/orbit.git
cd orbit
python3 -m unittest -v
```

With Underpaint on PATH, run any of these commands. Pass
`--binary /path/to/underpaint` to select a specific build.

```sh
python3 orbit.py --output study
python3 orbit.py --angle 1.1 --depth 6 --pause 0.8
python3 orbit.py --headless --size 800 --pause 0 --output proof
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
