from pyrogram import Client, filters
from pyrogram.enums import ParseMode
from pyrogram.types import CallbackQuery, InlineKeyboardButton as B, InlineKeyboardMarkup, Message

import database as db
import state
from clients import bot, user
from utils import kb
from utils.downloader import cleanup, download
from utils.helpers import dest_label, parse_chat_link
from utils.processor import watermark_video
from utils.uploader import upload

COMMANDS = ["start", "help", "plans", "admin", "ping", "cancel", "setdest",
            "transfer", "setrename", "setcaption", "setwatermark", "setthumb"]
MEDIA = ("video", "document", "audio", "photo", "animation")


@Client.on_callback_query(filters.regex("^bulk$"))
async def bulk_start(client: Client, query: CallbackQuery):
    if not await db.is_premium(query.from_user.id):
        return await query.answer("Plan chahiye", show_alert=True)
    state.set_state(query.from_user.id, "bulk_chat")
    await query.answer()
    await query.message.edit_text(
        "<b>📦 Bulk Copy</b>\n\nPublic channel link ya ID bhejo. "
        "Phir start ID aur end ID poochhunga.",
        reply_markup=kb.back_kb(),
        parse_mode=ParseMode.HTML,
    )


@Client.on_message(filters.private & filters.text & ~filters.command(COMMANDS))
async def bulk_steps(client: Client, message: Message):
    st = state.get_state(message.from_user.id)
    if not st or not st["name"].startswith("bulk_"):
        return

    step = st["name"]

    if step == "bulk_chat":
        chat = parse_chat_link(message.text)
        if not chat:
            return await message.reply_text("❌ Galat link")
        state.set_state(message.from_user.id, "bulk_start", chat=chat)
        return await message.reply_text("Start message ID bhejo:")

    if step == "bulk_start":
        if not message.text.strip().isdigit():
            return await message.reply_text("Number bhejo")
        state.set_state(message.from_user.id, "bulk_end",
                        chat=st["chat"], start=int(message.text))
        return await message.reply_text("End message ID bhejo:")

    if step == "bulk_end":
        if not message.text.strip().isdigit():
            return await message.reply_text("Number bhejo")
        db_user = await db.get_user(message.from_user.id)
        job = {
            "chat": st["chat"],
            "start": st["start"],
            "end": int(message.text),
            "dest": db_user.get("dest"),
            "prefs": db_user.get("prefs") or {},
        }
        state.set_state(message.from_user.id, "bulk_go", job=job)
        await message.reply_text(
            "<b>Confirm</b>\n"
            f"Chat: <code>{job['chat']}</code>\n"
            f"Range: {job['start']} → {job['end']}\n"
            f"Dest: {dest_label(job['dest'])}",
            reply_markup=InlineKeyboardMarkup(
                [[B("🚀 Start", callback_data="bulk_go"), B("✖️ Cancel", callback_data="home")]]
            ),
            parse_mode=ParseMode.HTML,
        )


@Client.on_callback_query(filters.regex("^bulk_go$"))
async def bulk_run(client: Client, query: CallbackQuery):
    st = state.get_state(query.from_user.id)
    if not st or st["name"] != "bulk_go":
        return await query.answer("Expired", show_alert=True)
    if state.is_busy(query.from_user.id):
        return await query.answer("Job running", show_alert=True)

    job = st["job"]
    state.set_busy(query.from_user.id)
    state.clear(query.from_user.id)
    await query.answer()

    settings = await db.get_settings()
    watermark = job["prefs"].get("watermark") or settings.get("watermark")
    caption = job["prefs"].get("caption")
    thumb = job["prefs"].get("thumb")
    dest = job["dest"]

    sent = failed = 0
    status = await query.message.edit_text("⏳ Bulk start…")

    for mid in range(job["start"], job["end"] + 1):
        paths = []
        try:
            message = await user.get_messages(job["chat"], mid)
            kind = next((k for k in MEDIA if getattr(message, k, None)), None)
            if not kind:
                continue

            paths.append(await download(user, message, kind))
            out = paths[-1]
            if watermark and kind in ("video", "animation"):
                wm_out = out + "_wm.mp4"
                await watermark_video(out, wm_out, watermark)
                paths.append(wm_out)
                out = wm_out

            chat = query.from_user.id if dest["kind"] == "pm" else dest["chat"]
            await upload(bot, user, chat, dest.get("topic"), out, kind, caption, None, thumb)
            sent += 1
        except Exception:
            failed += 1
        finally:
            cleanup(*paths)

        try:
            await status.edit_text(f"📦 {mid}/{job['end']} • ✅{sent} ❌{failed}")
        except Exception:
            pass

    await status.edit_text(f"✅ Bulk done • Sent {sent} • Failed {failed}")
    state.set_busy(query.from_user.id, False)
