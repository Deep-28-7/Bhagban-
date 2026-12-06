import asyncio
import os
import uuid

from config import WORK_DIR

EXT = {
    "video": ".mp4",
    "animation": ".mp4",
    "document": ".bin",
    "audio": ".mp3",
    "voice": ".ogg",
    "photo": ".jpg",
}


async def download(client, message, kind="document", progress=None):
    path = os.path.join(WORK_DIR, f"{uuid.uuid4().hex}{EXT.get(kind, '.bin')}")
    last = {"t": 0.0}

    async def cb(cur, total):
        if not progress or not total:
            return
        now = asyncio.get_event_loop().time()
        if now - last["t"] < 2.0:
            return
        last["t"] = now
        await progress(cur, total)

    await client.download_media(message, file_name=path, progress=cb)
    return path


def cleanup(*paths):
    for path in paths:
        try:
            if path and os.path.exists(path):
                os.remove(path)
        except OSError:
            pass
