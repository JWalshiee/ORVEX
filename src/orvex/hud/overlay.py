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

from dataclasses import field
from math import sin, cos, radians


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
    radar_contacts: list[tuple[float, float]] = field(
        default_factory=list
    )  # tuple format [angle, degrees] 0 deg = north, distance =1.0 radar edge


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
        self._y = surf.get_size()[1] - 40
        now = datetime.now()
        if now.minute != self._last_minute:
            self._text = now.strftime(
                "%Y-%m-%d %H:%M"
            )  # :%S if seconds needed, onte currently doesnt update fast enough
            self._last_minute = now.minute
        text_surf = self._font.render(self._text, True, self._color)
        x = (surf.get_width() - text_surf.get_width()) // 2
        surf.blit(text_surf, (x, self._y))


class CompassWidget(HudWidget):
    def __init__(self, font_name="consolas", size=24, color=(0, 255, 200)):
        self._font = pg.font.SysFont(font_name, size)
        self._color = color
        self._pos: tuple[int, int] = (20, 120)

    def draw(self, surf: pg.Surface, state: HudState) -> None:
        text_surf = self._font.render(str(state.heading), True, self._color)
        surf.blit(text_surf, self._pos)  # position is widget config, not a per-call arg


class RadarWidget(HudWidget):
    def __init__(
        self,
        radius,
        border_color=(50, 155, 235),
        fill_color=(25, 25, 55),
        north_color=(255, 0, 0),
        user_color=(0, 215, 255),
        contact_color=(0, 255, 35),
    ):
        self._radius = radius
        self._border_color = border_color
        self._fill_color = fill_color
        self._north_color = north_color
        self._user_color = user_color
        self._contact_color = contact_color
        self._border_width = 5
        self._contact_size = 5
        self._north_size = 5

    def draw(self, surf: pg.Surface, state: HudState) -> None:
        margin = 20
        x = surf.get_width() - self._radius - margin
        y = self._radius + margin
        pg.draw.circle(surf, self._fill_color, (x, y), self._radius)
        pg.draw.circle(
            surf, self._border_color, (x, y), self._radius, self._border_width
        )

        pg.draw.circle(surf, self._user_color, (x, y), self._contact_size)

        # north point — triangle pointing north, rotated by heading
        tip = (0, -(self._radius + self._border_width + self._north_size))
        base_l = (-self._north_size, -(self._radius - self._north_size))
        base_r = (self._north_size, -(self._radius - self._north_size))

        ang_rad = radians(state.heading)
        sin_a, cos_a = sin(ang_rad), cos(ang_rad)

        rotated = []
        for px, py in (tip, base_l, base_r):
            rx = px * cos_a - py * sin_a
            ry = px * sin_a + py * cos_a
            rotated.append((x + rx, y + ry))

        pg.draw.polygon(surf, self._north_color, rotated)

        # draw radar_contacts
        for angle, distance in state.radar_contacts:
            angle = angle + state.heading
            angle_radians = radians(angle)
            contact_x = x + sin(angle_radians) * distance * self._radius
            contact_y = y - cos(angle_radians) * distance * self._radius
            pg.draw.circle(
                surf, self._contact_color, (contact_x, contact_y), self._contact_size
            )


class Overlay:
    """
    Draws every widget onto a blank, transparent surface, in order.

    No longer takes the camera frame — the HUD surface and the camera
    frame travel through the pipeline independently now (see
    PipelineLoop.run() and DisplaySink.present()), so each can become its
    own GPU texture later without one being baked into the other.
    """

    def __init__(self, widgets: list[HudWidget], resolution: tuple[int, int]):
        self._widgets = widgets
        self._resolution = resolution

    def render(self, state: HudState) -> pg.Surface:
        surf = pg.Surface(self._resolution, pg.SRCALPHA)
        for widget in self._widgets:
            widget.draw(surf, state)
        return surf


class HudStateProvider:
    def __init__(self) -> None:
        self._frame_count = 0
        self._last_fps_time = time.time()
        self._fps = 0.0
        self._heading = 0.0

    def tick(self) -> HudState:
        self._frame_count += 1
        now = time.time()
        elapsed = now - self._last_fps_time
        if elapsed >= 1.0:
            self._fps = self._frame_count / elapsed
            self._frame_count = 0
            self._last_fps_time = now

        self._heading += 2  # temp heading movement for UI testing
        return HudState(
            radar_contacts=[
                (50, 0.2),
                (100, 0.7),
                (0, 0.2),
            ],  # placeholder radar contacts
            telemetry_text=f"FPS: {self._fps:.1f}",
            heading=self._heading,  # fake for now
            battery_pct=100.0,  # fake for now
        )
