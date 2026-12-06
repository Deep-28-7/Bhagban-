import datetime as dt

from pyrogram import Client, filters
from pyrogram.enums import ParseMode
from pyrogram.types import CallbackQuery, Message

import database as db
import state
from utils import kb
from utils.helpers import human_left


@Client.on_message(filters.private & filters.command("transfer"))
async def transfer_cmd(client: Client, message: Message):
    await start_transfer(client, message.chat.id, message.from_user.id, message)


@Client.on_callback_query(filters.regex("^xfer$"))
async def transfer_cb(client: Client, query: CallbackQuery):
    await query.answer()
    await start_transfer(client, query.message.chat.id, query.from_user.id, query.message)


async def start_transfer(client, chat_id, uid, target):
    db_user = await db.get_user(uid)
    if not db_user:
        return
    if db_user.get("plan_type") == "lifetime":
        text = "Lifetime plan transfer nahi hota."
        if isinstance(target, CallbackQuery):
            return await target.answer(text, show_alert=True)
        return await client.send_message(chat_id, text)
    if not db_user.get("expiry") or db_user["expiry"] <= dt.datetime.utcnow():
        text = "Active days nahi hain."
        if isinstance(target, CallbackQuery):
            return await target.answer(text, show_alert=True)
        return await client.send_message(chat_id, text)

    state.set_state(uid, "xfer_uid")
    text = (
        "<b>🔁 Premium Transfer</b>\n\n"
        f"Bacha hua: {human_left(db_user['expiry'])}\n\n"
        "Receiver ka UID bhejo:"
    )
    if isinstance(target, CallbackQuery):
        await target.message.edit_text(text, reply_markup=kb.back_kb(),
                                       parse_mode=ParseMode.HTML)
    else:
        await client.send_message(chat_id, text, reply_markup=kb.back_kb(),
                                  parse_mode=ParseMode.HTML)


@Client.on_message(filters.private & filters.text & ~filters.command(
    ["start", "help", "plans", "admin", "ping", "cancel", "setdest"]))
async def transfer_input(client: Client, message: Message):
    st = state.get_state(message.from_user.id)
    if not st:
        return

    if st["name"] == "xfer_uid":
        value = message.text.strip()
        if not value.isdigit():
            return await message.reply_text("Sirf numeric UID bhejo")
        receiver = int(value)
        if receiver == message.from_user.id:
            return await message.reply_text("Apne aap ko nahi bhej sakte")
        if not await db.get_user(receiver):
            return await message.reply_text("❌ Receiver ne bot start nahi kiya")
        state.set_state(message.from_user.id, "xfer_days", receiver=receiver)
        return await message.reply_text(
            f"Kitne din transfer karne hain?\nReceiver: <code>{receiver}</code>",
            parse_mode=ParseMode.HTML,
        )

    if st["name"] == "xfer_days":
        value = message.text.strip()
        if not value.isdigit():
            return await message.reply_text("Number bhejo")
        days = int(value)
        db_user = await db.get_user(message.from_user.id)
        left = (db_user["expiry"] - dt.datetime.utcnow()).total_seconds() / 86400
        if days < 1 or days > left:
            return await message.reply_text(f"1 se {int(left)} din ke beech bhejo")

        receiver = st["receiver"]
        await db.set_user(message.from_user.id,
                          expiry=db_user["expiry"] - dt.timedelta(days=days))
        await db.grant(receiver, days)
        state.clear(message.from_user.id)
        await message.reply_text(
            f"✅ {days} din transfer → <code>{receiver}</code>", parse_mode=ParseMode.HTML
        )
        try:
            await client.send_message(receiver, f"🎁 Tumhe {days} din ka premium mila hai.")
        except Exception:
            pass
