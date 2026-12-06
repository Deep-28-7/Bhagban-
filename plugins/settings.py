from pyrogram import Client, filters
from pyrogram.enums import ParseMode
from pyrogram.types import CallbackQuery, Message

import database as db
import state
from utils import kb
from utils.helpers import dest_label, parse_chat_link


async def send_dest_menu(client, chat_id, uid, edit=None):
    db_user = await db.get_user(uid)
    text = f"<b>📍 Destination</b>\n\nCurrent: {dest_label(db_user.get('dest'))}"
    markup = kb.dest_kb(db_user.get("dest"))
    if edit:
        await edit.edit_text(text, reply_markup=markup, parse_mode=ParseMode.HTML)
    else:
        await client.send_message(chat_id, text, reply_markup=markup,
                                  parse_mode=ParseMode.HTML)


@Client.on_message(filters.private & filters.command("setdest"))
async def setdest_cmd(client: Client, message: Message):
    await send_dest_menu(client, message.chat.id, message.from_user.id)


@Client.on_callback_query(filters.regex("^dest$"))
async def dest_cb(client: Client, query: CallbackQuery):
    await query.answer()
    await send_dest_menu(client, query.message.chat.id, query.from_user.id, query.message)


@Client.on_callback_query(filters.regex("^d_pm$"))
async def dest_pm(client: Client, query: CallbackQuery):
    await db.set_user(query.from_user.id, dest={"kind": "pm", "chat": query.from_user.id})
    await query.answer("Private chat set")
    await query.message.edit_text("📍 Destination: <b>Mera Private Chat</b>",
                                  reply_markup=kb.back_kb(), parse_mode=ParseMode.HTML)


@Client.on_callback_query(filters.regex("^d_ch$"))
async def dest_ch(client: Client, query: CallbackQuery):
    state.set_state(query.from_user.id, "dest_chat")
    await query.answer()
    await query.message.edit_text(
        "Channel/group ka ID ya public link bhejo.\n"
        "⚠️ Userbot us chat me admin hona chahiye.",
        reply_markup=kb.back_kb(),
        parse_mode=ParseMode.HTML,
    )


@Client.on_callback_query(filters.regex("^d_topic$"))
async def dest_topic(client: Client, query: CallbackQuery):
    state.set_state(query.from_user.id, "dest_topic")
    await query.answer()
    await query.message.edit_text("Topic ID bhejo (number):", reply_markup=kb.back_kb())


@Client.on_message(filters.private & filters.text & ~filters.command(
    ["start", "help", "plans", "admin", "ping", "cancel", "transfer"]))
async def dest_input(client: Client, message: Message):
    st = state.get_state(message.from_user.id)
    if not st:
        return

    if st["name"] == "dest_chat":
        chat = parse_chat_link(message.text)
        if not chat:
            return await message.reply_text("❌ Galat link")
        await db.set_user(message.from_user.id,
                          dest={"kind": "channel", "chat": chat, "topic": None})
        state.clear(message.from_user.id)
        return await message.reply_text(f"✅ Destination set: <code>{chat}</code>",
                                        parse_mode=ParseMode.HTML)

    if st["name"] == "dest_topic":
        value = message.text.strip()
        if not value.isdigit():
            return await message.reply_text("Number bhejo")
        db_user = await db.get_user(message.from_user.id)
        dest = db_user.get("dest") or {}
        if dest.get("kind") != "channel":
            return await message.reply_text("Pehle channel set karo")
        dest["topic"] = int(value)
        await db.set_user(message.from_user.id, dest=dest)
        state.clear(message.from_user.id)
        await message.reply_text(f"✅ Topic {value} set")


@Client.on_callback_query(filters.regex("^prefs$"))
async def prefs(client: Client, query: CallbackQuery):
    db_user = await db.get_user(query.from_user.id)
    p = db_user.get("prefs") or {}
    await query.answer()
    await query.message.edit_text(
        "<b>⚙️ Default Settings</b>\n\n"
        f"✏️ Rename: {p.get('rename') or '—'}\n"
        f"📝 Caption: {(p.get('caption') or '—')[:50]}\n"
        f"💧 Watermark: {p.get('watermark') or '—'}\n"
        f"🖼 Thumb: {'✅' if p.get('thumb') else '—'}\n\n"
        "<code>/setrename text</code>\n<code>/setcaption text</code>\n"
        "<code>/setwatermark text</code>\n<code>/setthumb</code> (photo pe reply)",
        reply_markup=kb.back_kb(),
        parse_mode=ParseMode.HTML,
    )


async def _pref(message, key, value):
    db_user = await db.get_user(message.from_user.id)
    p = db_user.get("prefs") or {}
    p[key] = value
    await db.set_user(message.from_user.id, prefs=p)
    await message.reply_text(f"✅ {key} updated")


@Client.on_message(filters.private & filters.command("setwatermark"))
async def set_watermark(client: Client, message: Message):
    parts = message.text.split(None, 1)
    await _pref(message, "watermark", parts[1] if len(parts) > 1 else None)


@Client.on_message(filters.private & filters.command("setcaption"))
async def set_caption(client: Client, message: Message):
    parts = message.text.split(None, 1)
    await _pref(message, "caption", parts[1] if len(parts) > 1 else None)


@Client.on_message(filters.private & filters.command("setrename"))
async def set_rename(client: Client, message: Message):
    parts = message.text.split(None, 1)
    await _pref(message, "rename", parts[1] if len(parts) > 1 else None)


@Client.on_message(filters.private & filters.command("setthumb") & filters.reply)
async def set_thumb(client: Client, message: Message):
    if not message.reply_to_message.photo:
        return await message.reply_text("Photo pe reply karo")
    await _pref(message, "thumb", message.reply_to_message.photo.file_id)
