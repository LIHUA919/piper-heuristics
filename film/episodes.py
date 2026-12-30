"""Film each complete, unaccelerated benchmark run.
The first and last stills hold only while START or END is visible."""

import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path

from cameras import view
from hud import annotate
from PIL import Image
from scene import HERE, Film

ORDER = {
    "placed": "02-jepa-recovery",
    "active": "02b-jepa-replan",
    "arrange": "01-jepa-arrange",
    "markers": "03-marker-insert",
    "earbud": "04-airpods-insert",
    "cube": "05-rubiks-turn",
}
OUT = Path(os.getenv("FILM_OUT", HERE / "build" / "videos"))
FPS = 30
W, H = 1920, 1080


def movie_cmd(path, w, h, audio=None, crf=16, threads=1, fps=30):
    return (
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-filter_threads",
            "1",
            "-f",
            "rawvideo",
            "-pixel_format",
            "rgb24",
            "-video_size",
            f"{w}x{h}",
            "-framerate",
            str(fps),
            "-i",
            "pipe:0",
        ]
        + (
            [
                "-i",
                str(audio),
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-ar",
                "48000",
                "-ac",
                "2",
                "-shortest",
            ]
            if audio
            else ["-an"]
        )
        + [
            "-vf",
            "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-threads",
            str(threads),
            "-crf",
            str(crf),
            "-maxrate",
            "14M",
            "-bufsize",
            "25M",
            "-g",
            str(fps * 2),
            "-keyint_min",
            str(fps // 2),
            "-profile:v",
            "high",
            "-level:v",
            "4.1",
            "-color_range",
            "tv",
            "-colorspace",
            "bt709",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-movflags",
            "+faststart",
            "-metadata",
            "title=" + path.stem,
            str(path),
        ]
    )


def full(tag):
    OUT.mkdir(exist_ok=True, parents=True)
    frames = HERE / "build" / tag
    frames.mkdir(exist_ok=True, parents=True)
    final = OUT / (ORDER[tag] + ".mp4")
    if final.exists():
        print(tag, "already rendered", flush=True)
        return
    names = HERE / "build" / (ORDER[tag] + ".mp4")
    f = Film(tag)
    count = math.ceil(FPS * f.end)
    intro = 33 if tag == "active" else 18
    end = 51
    proc = subprocess.Popen(movie_cmd(names, W, H), stdin=subprocess.PIPE)
    then = time.monotonic()
    try:
        for k in range(count + 1):
            t = min(f.end, k / FPS)
            cam = view(tag, t)
            fn = frames / f"{k:05}.jpg"
            if fn.is_file():
                base = Image.open(fn).convert("RGB")
            else:
                base = f.frame(t, cam, W, H, ss=1.25, quality=1, threads=3)
                if os.environ.get("FILM_CACHE") == "1":
                    base.save(fn, quality=97, subsampling=0)
            if k == 0:
                first = annotate(base.copy(), f, t, cam, freeze=True).tobytes()
                for j in range(intro):
                    proc.stdin.write(first)
            text = annotate(base, f, t, cam, finished=(k == count)).tobytes()
            for j in range(end if k == count else 1):
                proc.stdin.write(text)
            if k % 90 == 0 or k == count:
                print(
                    tag,
                    k,
                    count,
                    "elapsed",
                    round(time.monotonic() - then, 1),
                    "sec",
                    flush=True,
                )
    finally:
        proc.stdin.close()
        rc = proc.wait()
        if rc:
            raise RuntimeError("FFmpeg failed with status " + str(rc))
    verify_video(names, intro + count + end, W, H)
    names.replace(final)
    print(final, final.stat().st_size, "bytes", flush=True)


def verify_video(path, expected, w, h):
    info = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-count_frames",
                "-threads",
                "2",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=codec_name,width,height,pix_fmt,nb_read_frames,avg_frame_rate",
                "-of",
                "json",
                str(path),
            ]
        )
    )["streams"][0]
    assert (
        int(info["nb_read_frames"]) == expected
        and (info["width"], info["height"]) == (w, h)
        and info["pix_fmt"] == "yuv420p"
        and info["codec_name"] == "h264"
    ), info


if __name__ == "__main__":
    for tag in sys.argv[1:] or ORDER:
        full(tag)
