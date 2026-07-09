"""
The real-time pipeline core: capture -> process -> HUD -> display, on a loop.

GOAL: this is the module most likely to hit Python's ceiling later (frame
timing, latency, jitter). Design its public interface now so that a future
Rust/C++ core could sit behind the same shape without forcing a rewrite of
`capture/`, `hud/`, or `sim/`.

Rough shape:

    class PipelineLoop:
        def __init__(self, source: FrameSource, overlay: Overlay, sink: DisplaySink):
            ...
        def run(self) -> None:
            # while running: frame = source.read(); composited = overlay.render(...)
            # sink.present(composited); track frame timing
            ...
        def stop(self) -> None: ...

Things to think about:
- Frame timing / FPS tracking: measure loop time now so you have a baseline
  before you start optimizing anything. A simple rolling average is enough
  to start.
- Where does "sink" (the display target) come in? Probably another small
  interface implemented by `sim/` for now (a Pygame window) and by real
  display driver code later.
- Decide early: is this loop blocking/synchronous (simplest, good enough for
  a desktop prototype) or threaded/async (capture and render on separate
  threads to reduce latency)? Blocking is the right starting point — don't
  reach for threads until you've measured you need them.
- Graceful shutdown: window close / Ctrl+C should call `source.close()` and
  release camera/window resources cleanly.
"""
