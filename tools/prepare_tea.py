"""Convert original Blender renders into compact browser layers.

Usage: python tools/prepare_tea.py path/to/rendered/pngs
Optional asset-build dependency: Pillow. Not needed to run the game.
"""
import sys
from pathlib import Path
from PIL import Image, ImageFilter

source = Path(sys.argv[1])
destination = Path(__file__).resolve().parents[1] / "frontend" / "assets"
destination.mkdir(parents=True, exist_ok=True)
names = ("tea-full-sugar", "tea-partial", "tea-half", "tea-dissolved", "spoon-layer")
for name in names:
    with Image.open(source / (name + ".png")) as frame:
        if name != "spoon-layer":
            # Lightly remove sampling noise, preserving the glass and crystal texture.
            frame = frame.convert("RGB").filter(ImageFilter.MedianFilter(3)).filter(ImageFilter.GaussianBlur(.65))
        frame = frame.resize((480,480), Image.Resampling.LANCZOS)
        frame.save(destination / (name + ".webp"), format="WEBP", quality=87, method=6)
