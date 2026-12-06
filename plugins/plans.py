import datetime as dt
import io

import qrcode
from pyrogram import Client, filters
from pyrogram.enums import ParseMode
from pyrogram.types import CallbackQuery, InlineKeyboardButton as B, InlineKeyboardMarkup, Message

import database as db
import state
from config import ADMIN_IDS
from utils import kb


def upi_qr(upi, amount, note):
    url = f"upi://pay?pa={upi}&pn=Bot&am={amount}&cu=INR&tn={note}"
    buf = io.BytesIO()
    qrcode.make(url).save(buf, "PNG")
    buf.seek(0)
    return buf


@Client.on_message(filters.private & filters.command("plans"))
async def plans_cmd(client: Client, message: Message):
    await show_plans(client, message.chat.id, message)


@Client.on_callback_query(filters.regex("^plans$"))
async def plans_cb(client: Client, query: CallbackQuery):
    await show_plans(client, query.message.chat.id, query.message, query)


async def show_plans(client, chat_id, message, query=None):
    settings = await db.get_settings()
    text = (
        "<b>👑 Premium Plans</b>\n\n"
        "Plan chunne ke baad UPI QR milega. Payment karke screenshot + UTR bhejo, "
        "admin approve karega.\n\n"
        "♾ Lifetime plan expire nahi hota aur transfer nahi hota."
    )
    if query:
        await query.answer()
    await message.edit_text(
        text, reply_markup=kb.plans_kb(settings.get("plans", {})), parse_mode=ParseMode.HTML
    )


@Client.on_callback_query(filters.regex(r"^buy_(\d+)$"))
async def buy(client: Client, query: CallbackQuery):
    days = int(query.data.split("_")[1])
    settings = await db.get_settings()
    price = settings.get("plans", {}).get(str(days))
    if price is None:
        return await query.answer("Plan available nahi", show_alert=True)

    upi = settings.get("upi")
    await query.answer()
    await query.message.delete()
    await client.send_photo(
        query.from_user.id,
        upi_qr(upi, price, f"Plan {days}d"),
        caption=(
            f"<b>💰 Plan: {'Lifetime' if days == 0 else str(days) + ' Din'}</b>\n"
            f"💵 Amount: <b>₹{price}</b>\n\n"
            f"UPI ID: <code>{upi}</code>\n\n"
            "Payment ke baad <b>✅ Paid</b> dabao, phir screenshot + UTR bhejo."
        ),
        reply_markup=InlineKeyboardMarkup(
            [
                [B("✅ Paid", callback_data=f"paid_{days}_{price}")],
                [B("⬅️ Back", callback_data="plans")],
            ]
        ),
        parse_mode=ParseMode.HTML,
    )


@Client.on_callback_query(filters.regex(r"^paid_(\d+)_(\d+)$"))
async def paid(client: Client, query: CallbackQuery):
    _, days, price = query.data.split("_")
    state.set_state(query.from_user.id, "pay_proof", days=int(days), price=int(price))
    await query.answer()
    await query.message.edit_caption(
        "📸 Payment ka <b>screenshot</b> ya <b>UTR</b> bhejo.\n"
        f"Plan: {'Lifetime' if days == '0' else days + ' Din'} • ₹{price}",
        parse_mode=ParseMode.HTML,
    )


@Client.on_message(filters.private & ~filters.command(
    ["start", "help", "plans", "admin", "ping", "cancel", "setdest",
     "transfer", "setrename", "setcaption", "setwatermark", "setthumb"]))
async def pay_proof(client: Client, message: Message):
    st = state.get_state(message.from_user.id)
    if not st or st["name"] != "pay_proof":
        return

    doc = await db.payments.insert_one(
        {
            "uid": message.from_user.id,
            "days": st["days"],
            "amount": st["price"],
            "status": "pending",
            "utr": message.text or "",
            "proof": message.photo.file_id if message.photo else None,
            "created": dt.datetime.utcnow(),
        }
    )
    state.clear(message.from_user.id)
    await message.reply_text("🕓 Payment submit. Admin approve karega.")

    for admin_id in ADMIN_IDS:
        try:
            await client.send_message(
                admin_id,
                "<b>💰 New payment</b>\n"
                f"UID: <code>{message.from_user.id}</code>\n"
                f"Plan: {'Lifetime' if st['days'] == 0 else str(st['days']) + 'd'} ₹{st['price']}\n"
                f"UTR: <code>{message.text or '-'}</code>",
                reply_markup=InlineKeyboardMarkup(
                    [[B("✅ Approve", callback_data=f"ap_{doc.inserted_id}"),
                      B("❌ Reject", callback_data=f"rj_{doc.inserted_id}")]]
                ),
                parse_mode=ParseMode.HTML,
            )
        except Exception:
            pass
