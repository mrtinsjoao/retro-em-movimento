"""Renders the frames in parallel and joins them with the ffmpeg that comes with imageio-ffmpeg."""
import os
import subprocess
import tempfile
from multiprocessing import get_context
from pathlib import Path

import imageio_ffmpeg
import numpy as np
import skia

from .full import FullPainter
from .panel import PanelPainter
from .scene import FPS, H, W

_painter = None


def painter(scene):
    return {"painel": PanelPainter, "tela": FullPainter}[scene.layout](scene)


def _ready(scene):
    global _painter
    _painter = painter(scene)


def _render(job):
    first, last, target = job
    process = subprocess.Popen(
        [imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264",
         "-threads", "1", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-colorspace", "bt709",
         "-color_primaries", "bt709", "-color_trc", "bt709", target], stdin=subprocess.PIPE)
    for index in range(first, last):
        process.stdin.write(_painter.pixels(index).tobytes())
    process.stdin.close()
    if process.wait():
        raise RuntimeError("ffmpeg could not encode the video")
    return last - first


def save_video(scene, target, workers=None, progress=print):
    workers = workers or max(1, min(8, (os.cpu_count() or 2) - 1))
    with tempfile.TemporaryDirectory() as folder:
        edges = np.linspace(0, scene.frames, min(scene.frames, workers * 4) + 1).astype(int)
        parts = [str(Path(folder) / f"{i:03d}.mp4") for i in range(len(edges) - 1)]
        done, shown = 0, 0
        # spawn behaves the same on Linux, macOS and Windows
        with get_context("spawn").Pool(workers, _ready, (scene,)) as pool:
            for count in pool.imap_unordered(_render, [(int(a), int(b), p) for a, b, p in zip(edges, edges[1:], parts)]):
                done += count
                if done * 10 // scene.frames > shown:
                    shown = done * 10 // scene.frames
                    progress(f"  {shown * 10}%")
        listing = Path(folder) / "parts.txt"
        listing.write_text("".join(f"file '{Path(p).as_posix()}'\n" for p in parts), encoding="utf-8")
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i",
                        str(listing), "-c", "copy", "-movflags", "+faststart", str(target)], check=True)


def save_frame(scene, index, target):
    painter(scene).frame(index).makeImageSnapshot().save(str(target), skia.kPNG)
