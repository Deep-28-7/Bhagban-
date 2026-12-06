import os

from pyrogram import Client, filters
from pyrogram.enums import ParseMode
from pyrogram.types import CallbackQuery, Message

import database as db
import state
from clients import bot, user
from utils import kb
from utils.downloader import cleanup, download
from utils.helpers import bar, fmt_size, parse_msg_link
from utils.processor import probe_duration, watermark_image, watermark_video
from utils.uploader import upload

MEDIA_FIELDS = ("video", "document", "audio", "photo", "animation", "voice")
COMMANDS = ["start", "help", "plans", "admin", "ping", "cancel", "setdest",
            "transfer", "setrename", "setcaption", "setwatermark", "setthumb"]


def kind_of(message):
    return next((f for f in MEDIA_FIELDS if getattr(message, f, None)), None)


@Client.on_callback_query(filters.regex("^dl$"))
async def ask_link(client: Client, query: CallbackQuery):
    if not await db.is_premium(query.from_user.id):
        return await query.answer("Pehle plan lo", show_alert=True)
    state.set_state(query.from_user.id, "await_link")
    await query.answer()
    await query.message.edit_text(
        "<b>🎬 Download</b>\n\nRestricted chat ki video ka <b>message link</b> bhejo.\n"
        "Format: <code>https://t.me/c/1234567890/45</code>\n\n"
        "⚠️ Userbot us chat me member hona chahiye.",
        reply_markup=kb.back_kb(),
        parse_mode=ParseMode.HTML,
    )


@Client.on_message(filters.private & filters.text & ~filters.command(COMMANDS))
async def get_link(client: Client, message: Message):
    st = state.get_state(message.from_user.id)
    if not st or st["name"] != "await_link":
        return

    parsed = parse_msg_link(message.text)
    if not parsed:
        return await message.reply_text("❌ Link galat. Example: https://t.me/c/1234/56")

    chat, mid = parsed
    try:
        source = await user.get_messages(chat, mid)
    except Exception as exc:
        return await message.reply_text(f"❌ Message nahi mila.\n<code>{exc}</code>",
                                        parse_mode=ParseMode.HTML)

    kind = kind_of(source)
    if not kind:
        return await message.reply_text("❌ Is message me media nahi hai.")

    db_user = await db.get_user(message.from_user.id)
    prefs = db_user.get("prefs") or {}
    job = {
        "chat": chat,
        "mid": mid,
        "kind": kind,
        "rename": prefs.get("rename"),
        "caption": prefs.get("caption"),
        "watermark": prefs.get("watermark"),
        "thumb": prefs.get("thumb"),
        "dest": db_user.get("dest"),
    }
    state.set_state(message.from_user.id, "job", job=job)
    await message.reply_text(kb.preview_text(job), reply_markup=kb.job_kb(),
                             parse_mode=ParseMode.HTML)


@Client.on_callback_query(filters.regex("^job$"))
async def back_job(client: Client, query: CallbackQuery):
    st = state.get_state(query.from_user.id)
    if not st or st["name"] != "job":
        return await query.answer("Job expire", show_alert=True)
    await query.answer()
    await query.message.edit_text(kb.preview_text(st["job"]), reply_markup=kb.job_kb(),
                                  parse_mode=ParseMode.HTML)


@Client.on_callback_query(filters.regex("^j_(rename|caption|wm|thumb)$"))
async def job_field(client: Client, query: CallbackQuery):
    field = query.data.split("_")[1]
    st = state.get_state(query.from_user.id)
    if not st or st["name"] != "job":
        return await query.answer("Job expire", show_alert=True)
    state.set_state(query.from_user.id, "job_" + field, job=st["job"])
    await query.answer()
    hints = {
        "rename": "Naya file name bhejo.",
        "caption": "Naya caption bhejo. <code>-</code> = khali.",
        "wm": "Watermark text bhejo. <code>-</code> = hatana.",
        "thumb": "Thumbnail photo bhejo. <code>-</code> = default.",
    }
    await query.message.edit_text(hints[field], reply_markup=kb.back_kb("job"),
                                  parse_mode=ParseMode.HTML)


@Client.on_message(filters.private & ~filters.command(COMMANDS))
async def job_input(client: Client, message: Message):
    st = state.get_state(message.from_user.id)
    if not st or not st["name"].startswith("job_"):
        return

    field = st["name"].split("_", 1)[1]
    job = st["job"]

    if field == "thumb":
        if message.photo:
            job["thumb"] = message.photo.file_id
        elif (message.text or "").strip() == "-":
            job["thumb"] = None
    else:
        value = (message.text or "").strip()
        job["watermark" if field == "wm" else field] = None if value == "-" else value

    state.set_state(message.from_user.id, "job", job=job)
    await message.reply_text("✅ Update.\n\n" + kb.preview_text(job),
                             reply_markup=kb.job_kb(), parse_mode=ParseMode.HTML)


@Client.on_callback_query(filters.regex("^j_start$"))
async def run_job(client: Client, query: CallbackQuery):
    st = state.get_state(query.from_user.id)
    if not st or st["name"] != "job":
        return await query.answer("Job expire", show_alert=True)

    job = st["job"]
    if not job.get("dest"):
        return await query.answer("Pehle destination set karo", show_alert=True)
    if state.is_busy(query.from_user.id):
        return await query.answer("Ek job already chal rahi hai", show_alert=True)

    state.set_busy(query.from_user.id)
    state.clear(query.from_user.id)
    await query.answer()
    status = await query.message.edit_text("⏳ Fetching…")

    src = out = None
    try:
        message = await user.get_messages(job["chat"], job["mid"])

        async def progress(cur, total):
            try:
                await status.edit_text(
                    f"⬇️ Downloading {bar(cur * 100 // total)} "
                    f"({fmt_size(cur)}/{fmt_size(total)})",
                    parse_mode=ParseMode.HTML,
                )
            except Exception:
                pass

        src = await download(user, message, job["kind"], progress)

        if job.get("watermark") and job["kind"] in ("video", "animation", "photo"):
            await status.edit_text("💧 Watermark…")
            out = src + "_wm" + os.path.splitext(src)[1]
            if job["kind"] == "photo":
                await watermark_image(src, out, job["watermark"])
            else:
                await watermark_video(src, out, job["watermark"])
        else:
            out = src

        ext = os.path.splitext(src)[1]
        file_name = f"{job['rename']}{ext}" if job.get("rename") else None
        duration = await probe_duration(out) if job["kind"] in ("video", "animation") else 0

        await status.edit_text("⬆️ Uploading…")
        dest = job["dest"]
        chat = query.from_user.id if dest["kind"] == "pm" else dest["chat"]
        await upload(bot, user, chat, dest.get("topic"), out, job["kind"],
                     job.get("caption"), file_name, job.get("thumb"), duration)

        await status.edit_text(f"✅ <b>Done</b> → {chat}", parse_mode=ParseMode.HTML)
    except Exception as exc:
        await status.edit_text(f"❌ Error:\n<code>{str(exc)[:700]}</code>",
                               parse_mode=ParseMode.HTML)
    finally:
        cleanup(src, out)
        state.set_busy(query.from_user.id, False)
