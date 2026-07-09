# ORVEX

A cyberpunk-themed full head-covering helmet: passthrough cameras feed a HUD-augmented
view to a small integrated VR display (Bigscreen Beyond 2-style form factor), driven by
an onboard computer with room to grow into offsite compute / AI integration.

## Current phase: software-first prototyping

No hardware yet, by design. We're validating the core pipeline — camera capture,
processing, HUD compositing, real-time display — entirely on desktop before touching
any physical parts. The `sim/` module stands in for the real headset display; everything
else is written to be hardware-agnostic from day one so it can carry over later.

## Stack (current)

- Python 3.13, plain `venv` + `pip` (no packaging yet — kept scrappy until the shape
  of the project stabilizes)
- OpenCV — camera capture, frame processing / CV
- Pygame — HUD compositing/rendering (alpha layers, text, shapes) over OpenCV frames
- NumPy — array/frame math glue

Expect parts of the real-time pipeline to eventually need a rewrite in something faster
(C++/Rust) once Python's ceiling is hit — module boundaries below are drawn with that
in mind.

## Layout

```
src/orvex/
├── capture/   # camera input abstraction — source-agnostic (webcam now, real cams later)
├── hud/       # HUD widgets, layout, overlay rendering/compositing
├── pipeline/  # capture -> processing -> hud -> display loop, frame timing
├── sim/       # desktop simulator entrypoint (window + fake sensor/telemetry data)
└── core/      # shared config, logging, types
docs/
├── architecture.md   # module boundaries, data flow
└── research/         # hardware notes, DIY VR headset repo comparisons, prior art
tests/
scripts/       # one-off tools (benchmarks, calibration, etc.)
```

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Roadmap (loose)

1. Webcam passthrough + basic HUD overlay in a desktop window (proves the loop end to end)
2. HUD widget library (telemetry, compass, target markers, alerts)
3. Real CV work (edge/object detection, tracking) on top of the passthrough feed
4. Latency/perf profiling — identify what needs to move out of Python
5. Hardware research in parallel: cameras, compute boards, display module
6. Hardware prototyping once software is validated
