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

import pygame as pg
import time
import cv2

from orvex.capture.source import FrameSource
from orvex.hud.overlay import Overlay, HudStateProvider
from orvex.sim.desktop import PygameWindowSink


class PipelineLoop:
    def __init__(
        self,
        source: FrameSource,
        overlay: Overlay,
        display_sync: PygameWindowSink,
        state_provider: HudStateProvider,
    ) -> None:
        self.source = source
        self.overlay = overlay
        self.display_sync = display_sync
        self._running = False
        self.state_provider = state_provider
        self._output_resolution = (1280, 720)

    def run(self) -> None:
        frame_count = 0
        last_fps_time = time.time()
        self._running = True
        while self._running:
            for event in pg.event.get():
                if event.type == pg.QUIT:
                    self._running = False
                elif event.type == pg.KEYDOWN and event.key == pg.K_q:
                    self._running = False

            frame = self.source.read()
            if frame is None:
                continue  # transient bad read - just try again next tick
            frame = cv2.resize(frame, self._output_resolution)

            state = self.state_provider.tick()
            surf = self.overlay.render(frame, state)

            self.display_sync.present(surf)

            frame_count += 1
            now = time.time()
            elapsed = now - last_fps_time
            if elapsed >= 1.0:
                print(f"FPS: {frame_count / elapsed:.1f}")
                frame_count = 0
                last_fps_time = now
        self.source.close()
