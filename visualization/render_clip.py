"""Rend output/clip.mp4 et output/poster.png image par image depuis visualization/index.html?clip=1."""
import subprocess
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
FPS, DUR, POSTER = 30, 12, 7.6


def main(frames_dir=None, every=1):
    tmp = Path(frames_dir or tempfile.mkdtemp())
    tmp.mkdir(parents=True, exist_ok=True)
    n = FPS * DUR
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        g = b.new_page(viewport=dict(width=1080, height=1080), device_scale_factor=1)
        err = []
        g.on("pageerror", lambda e: err.append(str(e)))
        g.goto((ROOT / "visualization" / "index.html").as_uri() + "?clip=1")
        g.wait_for_function("window.READY===true", timeout=60000)
        for i in range(0, n, every):
            g.evaluate("t=>renderFrame(t)", i / n)
            g.screenshot(path=str(tmp / f"f{i:04d}.png"))
        g.evaluate("t=>renderFrame(t)", POSTER / DUR)
        g.screenshot(path=str(ROOT / "output" / "poster.png"))
        b.close()
        if err:
            sys.exit("erreurs JS : " + "; ".join(err))
    if every == 1:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(tmp / "f%04d.png"), "-c:v", "libx264", "-preset", "slow",
                        "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-threads", "3", str(ROOT / "output" / "clip.mp4")], check=True)
    print("ok", tmp)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None, int(sys.argv[2]) if len(sys.argv) > 2 else 1)
