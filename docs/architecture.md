# ORVEX Architecture

## Guiding principle

Module boundaries mirror the eventual hardware boundaries. Nothing in
`hud/` or `pipeline/` should know whether frames come from a laptop webcam
or a real onboard camera; nothing should know whether the display target is
a desktop window or a real HUD panel. This is what lets pieces get swapped —
or rewritten entirely in a faster language — without cascading rewrites.

## Data flow (current phase)

```
 WebcamSource (capture/)
        │  raw BGR frame (numpy array)
        ▼
   Overlay.render (hud/)
        │  composited Pygame surface (frame + HUD widgets)
        ▼
 PygameWindowSink (sim/)
        │
        ▼
   desktop window
```

`pipeline/loop.py` is the conductor that ties source -> overlay -> sink
together on a loop and tracks frame timing.

## Interfaces to define (see module docstrings for suggested shapes)

- `FrameSource` (capture/source.py) — `open()`, `read()`, `close()`, `resolution`
- `HudWidget` / `Overlay` (hud/overlay.py) — composable draw units + a renderer
- `DisplaySink` (implemented in sim/, consumed by pipeline/) — `present(surface)`
- `PipelineLoop` (pipeline/loop.py) — owns the run loop + frame timing

## Why Python now, and where it'll likely need to change

Python + OpenCV + Pygame is the right choice for validating the *design* of
the pipeline and the HUD/UX. The likely future pressure point is
`pipeline/loop.py` — real-time frame timing, latency, and jitter — once
we're pushing more processing (CV, tracking, AI) per frame. Because the
interfaces above are stable contracts, that loop (or pieces of the
processing chain) can eventually be swapped in for a Rust/C++ implementation
(e.g. via PyO3 or a small subprocess/IPC boundary) without needing to
rewrite `capture/`, `hud/`, or `sim/`.

## Open questions / decisions log

(Add entries here as you make real architectural decisions, so context
doesn't get lost across sessions.)

- [ ] Blocking vs threaded pipeline loop
- [ ] HudState data model
- [ ] Camera source retry/error-handling policy
