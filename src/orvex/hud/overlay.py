"""
HUD overlay / compositing layer.

GOAL: take a raw camera frame (numpy array from `capture/`) plus some HUD state
(telemetry values, markers, alerts) and produce a composited frame ready for
display. This is the "cyberpunk visor" layer.

Recommended approach discussed: OpenCV owns the frame, Pygame owns the HUD
drawing. Rough shape:

    def frame_to_surface(frame: np.ndarray) -> pygame.Surface:
        # BGR (OpenCV) -> RGB, swap axes, cv2 array -> pygame Surface
        ...

    class HudWidget(ABC):
        def draw(self, surface: pygame.Surface, state: HudState) -> None: ...

    class Overlay:
        def __init__(self, widgets: list[HudWidget]): ...
        def render(self, frame: np.ndarray, state: HudState) -> pygame.Surface:
            surface = frame_to_surface(frame)
            for widget in self.widgets:
                widget.draw(surface, state)
            return surface

Things to think about:
- Widgets should be small, composable, independently testable (crosshair,
  compass, telemetry readout, alert banner, etc.) rather than one giant
  draw function.
- `HudState` is probably a simple dataclass for now (heading, battery,
  detected objects, whatever) — fake/random data in the sim, real sensor
  data later.
- Alpha blending for that "glass HUD" look — Pygame surfaces support
  per-surface alpha; keep HUD elements on a separate transparent surface
  from the camera feed so you can tune opacity independently.
- Keep this module free of anything webcam-specific or window-specific —
  it should work whether the destination is a desktop window or (later) a
  real display panel.
"""

import numpy as np
import pygame as pg
import cv2


def frame_to_surface(frame: np.ndarray) -> pg.Surface:
    frame = np.transpose(frame, (1, 0, 2))
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    surf = pg.surfarray.make_surface(frame_rgb)

    return surf
