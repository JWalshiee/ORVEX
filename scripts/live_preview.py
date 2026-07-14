"""
TEMPORARY manual visual test — not part of the real ORVEX pipeline.
Live-previews WebcamSource -> frame_to_surface in a Pygame window so you can
eyeball color/orientation correctness in real time.

Run:
    PYTHONPATH=src python scripts/live_preview.py

Quit:
    press 'q' or close the window, or Ctrl+C in the terminal.

Delete this file once hud/overlay.py and pipeline/loop.py make it redundant.
"""

import sys
import pygame as pg

sys.path.insert(0, "src")

from orvex.capture.source import WebcamSource
from orvex.hud.overlay import frame_to_surface, TelemetryText, CrossHair


def main() -> None:
    pg.init()
    window = None

    # UI elements
    telemetry_text = TelemetryText()
    crosshair = CrossHair()

    with WebcamSource(camIndex=0) as cam:
        running = True

        while running:
            for event in pg.event.get():
                if event.type == pg.QUIT:
                    running = False
                elif event.type == pg.KEYDOWN and event.key == pg.K_q:
                    running = False

            frame = cam.read()
            if frame is None:
                continue  # transient bad read - just try again next tick

            surf = frame_to_surface(frame)
            w, h = surf.get_size()
            # UI
            telemetry_text.draw(surf, "Hello 12345")
            crosshair.draw(surf, (w // 2, h // 2))

            if window is None:
                window = pg.display.set_mode(surf.get_size())
                pg.display.set_caption("ORVEX live preview (temporary)")

            window.blit(surf, (0, 0))
            pg.display.flip()

    pg.quit()


if __name__ == "__main__":
    main()
