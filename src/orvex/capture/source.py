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

cap = cv2.VideoCapture(0)


if not cap.isOpened():
    print("Error: Could not open the camera.")
    exit()

print("Press 'q' to exit the video stream.")

while True:
    ret, frame = cap.read()

    if not ret:
        print("Error: Failed to grab frame.")
        break

    cv2.imshow('Real-Time Camera Feed', frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
