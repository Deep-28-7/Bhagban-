import time

from pyrogram import Client, filters
from pyrogram.enums import ParseMode
from pyrogram.types import CallbackQuery, Message

import database as db
import state
from config import ADMIN_IDS
from utils import kb
from utils.helpers import dest_label, human_left

START_TS = time.time()


async def send_home(client, chat_id, uid, edit=None):
    db_user = await db.get_user(uid)
    if not db_user:
        return
    plan = "♾ Lifetime" if db_user["plan_type"] == "lifetime" else (
        f"⏳ {human_left(db_user.get('expiry'))}"
        if db_user.get("plan_type") == "days" else "❌ Free"
    )
    text = (
        "<b>🏠 Main Menu</b>\n\n"
        f"👤 <code>{uid}</code>\n"
        f"📦 Plan: {plan}\n"
        f"📍 Destination: {dest_label(db_user.get('dest'))}"
    )
    if not await db.is_premium(uid):
        text += "\n\n⚠️ Active plan nahi hai — Plans kholo."
    markup = kb.main_kb(uid in ADMIN_IDS)
    if edit:
        await edit.edit_text(text, reply_markup=markup, parse_mode=ParseMode.HTML)
    else:
        await client.send_message(chat_id, text, reply_markup=markup,
                                  parse_mode=ParseMode.HTML)


@Client.on_message(filters.private & filters.command("start"))
async def start(client: Client, message: Message):
    db_user = await db.get_user(message.from_user.id)
    if not db_user or not db_user.get("logged_in"):
        return await message.reply_text(
            "<b>👋 Swagat hai!</b>\n\n"
            "Ye bot restricted/private chat ki videos download karke channel, "
            "topic ya private chat me transfer karta hai.\n\n"
            "Shuru karne ke liye login karo.",
            reply_markup=kb.login_kb(),
            parse_mode=ParseMode.HTML,
        )
    await send_home(client, message.chat.id, message.from_user.id)


@Client.on_message(filters.private & filters.command("ping"))
async def ping(client: Client, message: Message):
    await message.reply_text(f"🏓 Pong • uptime {int(time.time() - START_TS)}s")


@Client.on_message(filters.private & filters.command("cancel"))
async def cancel(client: Client, message: Message):
    state.clear(message.from_user.id)
    await message.reply_text("✖️ Cancelled.", reply_markup=kb.back_kb())


@Client.on_callback_query(filters.regex("^login$"))
async def login(client: Client, query: CallbackQuery):
    await db.ensure_user(
        query.from_user.id, query.from_user.first_name, query.from_user.username
    )
    await db.set_user(query.from_user.id, logged_in=True)
    await query.answer("Login ho gaya")
    await query.message.edit_text(
        "<b>✅ Login successful.</b>\n\nMenu se kaam shuru karo.",
        reply_markup=kb.main_kb(query.from_user.id in ADMIN_IDS),
        parse_mode=ParseMode.HTML,
    )


@Client.on_callback_query(filters.regex("^home$"))
async def home(client: Client, query: CallbackQuery):
    state.clear(query.from_user.id)
    await query.answer()
    await send_home(client, query.message.chat.id, query.from_user.id, edit=query.message)


@Client.on_callback_query(filters.regex("^profile$"))
async def profile(client: Client, query: CallbackQuery):
    db_user = await db.get_user(query.from_user.id)
    await query.answer()
    if not db_user:
        return
    joined = db_user["joined"].strftime("%d-%m-%Y") if db_user.get("joined") else "-"
    await query.message.edit_text(
        "<b>👤 Profile</b>\n\n"
        f"🆔 UID: <code>{query.from_user.id}</code>\n"
        f"👤 Name: {db_user.get('name') or '-'}\n"
        f"📦 Plan: {db_user.get('plan_type')}\n"
        f"⏳ Expiry: {human_left(db_user.get('expiry'))}\n"
        f"📍 Destination: {dest_label(db_user.get('dest'))}\n"
        f"📅 Joined: {joined}",
        reply_markup=kb.back_kb(),
        parse_mode=ParseMode.HTML,
    )
