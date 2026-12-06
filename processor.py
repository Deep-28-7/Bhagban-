import asyncio

from config import FONT_PATH
from utils.helpers import esc


async def _run(args):
    proc = await asyncio.create_subprocess_exec(
        *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    _, err = await proc.communicate()
    if proc.returncode != 0:
        raise RuntimeError(err.decode(errors="ignore")[-800:])


async def watermark_video(src, dst, text, font=None):
    font = font or FONT_PATH
    vf = (
        f"drawtext=fontfile={font}:text='{esc(text)}'"
        ":fontcolor=white@0.6:fontsize=h/26:x=w-tw-24:y=h-th-24"
        ":box=1:boxcolor=black@0.28:boxborderw=10"
    )
    await _run(
        [
            "ffmpeg", "-y", "-i", src, "-vf", vf,
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
            "-c:a", "copy", "-movflags", "+faststart", dst,
        ]
    )


async def watermark_image(src, dst, text, font=None):
    font = font or FONT_PATH
    vf = (
        f"drawtext=fontfile={font}:text='{esc(text)}'"
        ":fontcolor=white@0.7:fontsize=h/20:x=w-tw-18:y=h-th-18"
        ":box=1:boxcolor=black@0.3:boxborderw=8"
    )
    await _run(["ffmpeg", "-y", "-i", src, "-vf", vf, dst])


async def probe_duration(src):
    proc = await asyncio.create_subprocess_exec(
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=nw=1:nk=1", src,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    out, _ = await proc.communicate()
    try:
        return int(float(out.decode().strip()))
    except (ValueError, AttributeError):
        return 0
