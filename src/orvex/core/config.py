"""
Shared config for ORVEX modules — resolution, target FPS, HUD colors/theme,
paths, etc.

Keep this dumb and simple for now: a dataclass or even just module-level
constants. Reach for something like a YAML/JSON config file only once you
have actual settings that need to change per-run (e.g. different camera
indices, different HUD themes) rather than guessing ahead of time.
"""
