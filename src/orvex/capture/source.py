"""
Camera source abstraction.

GOAL: `pipeline/` should never know or care whether frames come from a laptop
webcam, a Raspberry Pi camera, or a pair of stereo cameras on the real helmet.
Everything downstream just wants: "give me the next frame, as a numpy array,
in BGR (OpenCV's native order)."

Design this as a small interface (e.g. an abstract base class or a Protocol)
that concrete sources implement:

    class FrameSource(ABC):
        def open(self) -> None: ...
        def read(self) -> np.ndarray | None: ...   # None on read failure
        def close(self) -> None: ...
        @property
        def resolution(self) -> tuple[int, int]: ...

Then a `WebcamSource(FrameSource)` wraps cv2.VideoCapture for the desktop demo.
Later a `PiCameraSource` or `StereoCameraSource` can implement the same
interface without touching pipeline/hud code at all.

Things to think about as you build this:
- What happens on a dropped frame / camera disconnect? Should `read()` raise,
  return None, or retry internally? Pick one and document it.
- Do you want a context manager (`with WebcamSource(...) as cam:`) for
  open/close safety?
- Resolution/FPS should be queryable, not assumed, since real cameras will
  differ from your laptop webcam.
"""

import cv2
import numpy as np
from abc import ABC, abstractmethod


class FrameSource(ABC):
    @abstractmethod
    def open(self) -> None: ...
    @abstractmethod
    def read(self) -> np.ndarray | None: ...
    @abstractmethod
    def close(self) -> None: ...
    @property
    @abstractmethod
    def resolution(self) -> tuple[int, int]: ...


class WebcamSource(FrameSource):
    def __init__(self, camIndex) -> None:
        self._camIndex = camIndex

    def __enter__(self):
        self.open()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
        return False

    @property
    def resolution(self) -> tuple[int, int]:
        w = int(self._cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        return (w, h)

    def open(self) -> None:
        self._cap = cv2.VideoCapture(self._camIndex)
        if not self._cap.isOpened():
            raise RuntimeError(
                f"Error: Could not open the camera at index {self._camIndex}"
            )

    def read(self) -> np.ndarray | None:
        ret, frame = self._cap.read()

        if not ret:
            return None
        return frame

    def close(self) -> None:
        self._cap.release()


if __name__ == "__main__":
    cam = WebcamSource(camIndex=0)
    cam.open()
    while True:
        frame = cam.read()
        if frame is None:
            break
        cv2.imshow("ORVEX capture smoke test", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
    cam.close()
    cv2.destroyAllWindows()
