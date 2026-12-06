import os

from pyrogram.enums import ParseMode

from config import MAX_FILE_MB


async def upload(bot, user, chat, thread_id, path, kind, caption=None,
                 file_name=None, thumb=None, duration=0):
    size_mb = os.path.getsize(path) / (1024 * 1024)
    client = bot if size_mb < MAX_FILE_MB else user

    extra = {"message_thread_id": thread_id} if thread_id else {}
    caption = caption or ""
    thumb_kw = {"thumb": thumb} if thumb and kind in ("video", "document", "audio") else {}

    if kind == "video":
        return await client.send_video(
            chat_id=chat, video=path, caption=caption, file_name=file_name,
            duration=duration, supports_streaming=True,
            parse_mode=ParseMode.HTML, **extra, **thumb_kw,
        )
    if kind == "photo":
        return await client.send_photo(
            chat_id=chat, photo=path, caption=caption,
            parse_mode=ParseMode.HTML, **extra,
        )
    if kind == "audio":
        return await client.send_audio(
            chat_id=chat, audio=path, caption=caption, file_name=file_name,
            duration=duration, parse_mode=ParseMode.HTML, **extra, **thumb_kw,
        )
    return await client.send_document(
        chat_id=chat, document=path, caption=caption, file_name=file_name,
        parse_mode=ParseMode.HTML, **extra, **thumb_kw,
    )
