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
