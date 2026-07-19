"""
Desktop simulator entrypoint — the throwaway stand-in for the real helmet display.

GOAL: prove the full pipeline works end-to-end (webcam -> HUD -> on-screen
window) without any VR/hardware dependency. This module is explicitly NOT
part of ORVEX's core design — it just needs to satisfy whatever `DisplaySink`
/ `FrameSource` interfaces `pipeline/` and `capture/` define, so it can be
deleted or replaced later without anyone caring.

Rough shape:

    class PygameWindowSink:
        '''Implements the pipeline's DisplaySink interface using a Pygame window.'''
        def __init__(self, resolution: tuple[int, int]): ...
        def present(self, surface: pygame.Surface) -> None: ...

    def main():
        source = WebcamSource(...)
        overlay = Overlay(widgets=[...])
        sink = PygameWindowSink(...)
        loop = PipelineLoop(source, overlay, sink)
        loop.run()

    if __name__ == "__main__":
        main()

Things to think about:
- This is also a good place for fake/randomized HudState data (fake battery
  drain, fake heading) until real sensors exist.
- Keep simulator-only hacks (keyboard input standing in for head tracking,
  etc.) contained here — don't let them leak into `capture/`, `hud/`, or
  `pipeline/`.
- This is your literal `python -m orvex.sim.desktop` entrypoint for now.
"""

from abc import ABC, abstractmethod
import numpy as np
import pygame as pg

from orvex.capture.source import WebcamSource
from orvex.hud.overlay import (
    CompassWidget,
    HudStateProvider,
    RadarWidget,
    TelemetryText,
    CrossHair,
    Overlay,
    DateTimeWidget,
)


class DisplaySink(ABC):
    @abstractmethod
    def present(self, frame: np.ndarray, hud_surf: pg.Surface) -> None: ...


class PygameWindowSink(DisplaySink):
    def __init__(self, caption: str = "ORVEX"):
        self._caption = caption
        self._window: pg.Surface | None = None

    def present(self, frame: np.ndarray, hud_surf: pg.Surface) -> None:
        from orvex.hud.overlay import frame_to_surface

        base = frame_to_surface(frame)
        base.blit(hud_surf, (0, 0))

        if self._window is None:
            self._window = pg.display.set_mode(base.get_size())
            pg.display.set_caption(self._caption)
        self._window.blit(base, (0, 0))
        pg.display.flip()


def main() -> None:
    from orvex.pipeline.loop import PipelineLoop

    pg.init()
    cam = WebcamSource(camIndex=0)
    cam.open()
    overlay = Overlay(
        widgets=[
            TelemetryText(),
            CrossHair(),
            DateTimeWidget(),
            RadarWidget(radius=80),
            CompassWidget(),
        ],
        resolution=(1280, 720),
    )
    sink = PygameWindowSink()
    state_provider = HudStateProvider()
    loop = PipelineLoop(
        source=cam, overlay=overlay, display_sync=sink, state_provider=state_provider
    )
    try:
        loop.run()
    finally:
        pg.quit()


if __name__ == "__main__":
    main()
