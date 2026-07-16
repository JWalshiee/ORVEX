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

from abc import ABC, abstractmethod
from dataclasses import dataclass
import time
from datetime import datetime


def frame_to_surface(frame: np.ndarray) -> pg.Surface:
    frame = np.transpose(frame, (1, 0, 2))
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    surf = pg.surfarray.make_surface(frame_rgb)

    return surf


@dataclass
class HudState:
    telemetry_text: str = ""
    heading: float = 0.0
    battery_pct: float = 100.0


class HudWidget(ABC):
    """
    Base contract every HUD widget must follow: draw(surf, state).

    This class has no real logic of its own -- it exists purely so Python
    enforces that every widget implements draw() with this signature.
    Per-instance config (font, color, size, position) belongs in each
    subclass's __init__, set once when the widget is created. Only data
    that changes frame-to-frame should come from `state`.
    """

    @abstractmethod
    def draw(self, surf: pg.Surface, state: HudState) -> None: ...


class TelemetryText(HudWidget):
    def __init__(
        self,
        font_name: str = "consolas",
        size: int = 24,
        color: tuple[int, int, int] = (0, 255, 200),
        pos: tuple[int, int] = (20, 20),
    ):
        self._font = pg.font.SysFont(font_name, size)
        self._color = color
        self._pos = pos

    def draw(self, surf: pg.Surface, state: HudState) -> None:
        text_surf = self._font.render(state.telemetry_text, True, self._color)
        surf.blit(text_surf, self._pos)  # position is widget config, not a per-call arg


class CrossHair(HudWidget):
    def __init__(self, size: int = 10, color: tuple[int, int, int] = (0, 255, 0)):
        self._size = size
        self._color = color

    def draw(self, surf: pg.Surface, state: HudState) -> None:
        # CrossHair doesn't need anything from `state` yet -- it still takes
        # the parameter to satisfy the shared HudWidget interface.
        w, h = surf.get_size()
        cx, cy = w // 2, h // 2
        pg.draw.line(surf, self._color, (cx - self._size, cy), (cx + self._size, cy), 2)
        pg.draw.line(surf, self._color, (cx, cy - self._size), (cx, cy + self._size), 2)


class DateTimeWidget(HudWidget):
    def __init__(self, font_name="consolas", size=24, color=(0, 255, 200), y=20):
        self._font = pg.font.SysFont(font_name, size)
        self._color = color
        self._y = y
        self._text = ""
        self._last_minute = -1

    def draw(self, surf: pg.Surface, state: HudState) -> None:
        now = datetime.now()
        if now.minute != self._last_minute:
            self._text = now.strftime(
                "%Y-%m-%d %H:%M"
            )  # :%S if seconds needed, onte currently doesnt update fast enough
            self._last_minute = now.minute
        text_surf = self._font.render(self._text, True, self._color)
        x = (surf.get_width() - text_surf.get_width()) // 2
        surf.blit(text_surf, (x, self._y))


class Overlay:
    """
    Ties a list of widgets to a camera frame: converts the frame to a
    surface, then draws every widget on top of it, in order.
    """

    def __init__(self, widgets: list[HudWidget]):
        self._widgets = widgets

    def render(self, frame: np.ndarray, state: HudState) -> pg.Surface:
        surf = frame_to_surface(frame)
        for widget in self._widgets:
            widget.draw(surf, state)
        return surf


class HudStateProvider:
    def __init__(self) -> None:
        self._frame_count = 0
        self._last_fps_time = time.time()
        self._fps = 0.0

    def tick(self) -> HudState:
        self._frame_count += 1
        now = time.time()
        elapsed = now - self._last_fps_time
        if elapsed >= 1.0:
            self._fps = self._frame_count / elapsed
            self._frame_count = 0
            self._last_fps_time = now
        return HudState(
            telemetry_text=f"FPS: {self._fps:.1f}",
            heading=0.0,  # fake for now
            battery_pct=100.0,  # fake for now
        )
