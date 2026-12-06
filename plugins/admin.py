from bson import ObjectId
from pyrogram import Client, filters
from pyrogram.enums import ParseMode
from pyrogram.types import CallbackQuery, InlineKeyboardButton as B, InlineKeyboardMarkup, Message

import database as db
import state
from clients import user
from config import ADMIN_IDS
from utils.helpers import human_left

admin_only = filters.user(ADMIN_IDS)

PROMPTS = {
    "upi": "UPI ID bhejo",
    "qr": "QR photo bhejo",
    "wm": "Watermark text bhejo",
    "cap": "Caption template bhejo",
    "join": "Chat link bhejo (userbot join karega)",
    "plans": "Format: <days> <price>",
    "ban": "UID bhejo",
    "unban": "UID bhejo",
    "grant": "Format: <uid> <days>  (0 = lifetime)",
    "revoke": "UID bhejo",
}


def panel_kb():
    return InlineKeyboardMarkup(
        [
            [B("📊 Stats", callback_data="a_stats"), B("💰 Pending", callback_data="a_pending")],
            [B("👥 Users", callback_data="a_users"), B("📢 Broadcast", callback_data="a_cast")],
            [B("🏦 UPI", callback_data="a_upi"), B("🖼 QR", callback_data="a_qr")],
            [B("💧 Watermark", callback_data="a_wm"), B("📝 Caption", callback_data="a_cap")],
            [B("🔗 Userbot join", callback_data="a_join"), B("💵 Plan edit", callback_data="a_plans")],
            [B("🚫 Ban", callback_data="a_ban"), B("♻️ Unban", callback_data="a_unban")],
            [B("🎁 Grant", callback_data="a_grant"), B("🔻 Revoke", callback_data="a_revoke")],
            [B("⬅️ Home", callback_data="home")],
        ]
    )


@Client.on_message(filters.command("admin") & admin_only)
async def admin_cmd(client: Client, message: Message):
    await message.reply_text("<b>👨‍💼 Admin Panel</b>", reply_markup=panel_kb(),
                             parse_mode=ParseMode.HTML)


@Client.on_callback_query(filters.regex("^admin$") & admin_only)
async def admin_cb(client: Client, query: CallbackQuery):
    await query.answer()
    await query.message.edit_text("<b>👨‍💼 Admin Panel</b>", reply_markup=panel_kb(),
                                  parse_mode=ParseMode.HTML)


@Client.on_callback_query(filters.regex("^a_stats$") & admin_only)
async def stats(client: Client, query: CallbackQuery):
    await query.answer()
    await query.message.edit_text(
        "<b>📊 Stats</b>\n\n"
        f"👥 Users: {await db.total_users()}\n"
        f"👑 Premium: {await db.premium_users()}\n"
        f"💰 Pending: {await db.pending_payments()}",
        reply_markup=InlineKeyboardMarkup([[B("⬅️ Back", callback_data="admin")]]),
        parse_mode=ParseMode.HTML,
    )


@Client.on_callback_query(filters.regex("^a_pending$") & admin_only)
async def pending(client: Client, query: CallbackQuery):
    await query.answer()
    count = 0
    async for pay in db.payments.find({"status": "pending"}).limit(10):
        count += 1
        markup = InlineKeyboardMarkup(
            [[B("✅ Approve", callback_data=f"ap_{pay['_id']}"),
              B("❌ Reject", callback_data=f"rj_{pay['_id']}")]]
        )
        text = (
            f"UID: <code>{pay['uid']}</code>\n"
            f"Plan: {'Lifetime' if pay['days'] == 0 else str(pay['days']) + 'd'} "
            f"₹{pay['amount']}\n"
            f"UTR: <code>{pay.get('utr') or '-'}</code>"
        )
        if pay.get("proof"):
            await client.send_photo(query.from_user.id, pay["proof"], caption=text,
                                    reply_markup=markup, parse_mode=ParseMode.HTML)
        else:
            await client.send_message(query.from_user.id, text, reply_markup=markup,
                                      parse_mode=ParseMode.HTML)
    if not count:
        await client.send_message(query.from_user.id, "Koi pending nahi.")


@Client.on_callback_query(filters.regex(r"^ap_") & admin_only)
async def approve(client: Client, query: CallbackQuery):
    pay = await db.payments.find_one({"_id": ObjectId(query.data[3:])})
    if not pay or pay["status"] != "pending":
        return await query.answer("Already processed", show_alert=True)

    await db.payments.update_one({"_id": pay["_id"]}, {"$set": {"status": "approved"}})
    await db.grant(pay["uid"], pay["days"])
    await query.answer("Approved")
    if query.message.caption:
        await query.message.edit_caption("✅ Approved")
    else:
        await query.message.edit_text("✅ Approved")
    try:
        await client.send_message(pay["uid"], "✅ Payment approve, plan active hai.")
    except Exception:
        pass


@Client.on_callback_query(filters.regex(r"^rj_") & admin_only)
async def reject(client: Client, query: CallbackQuery):
    pay = await db.payments.find_one({"_id": ObjectId(query.data[3:])})
    if not pay:
        return await query.answer()
    await db.payments.update_one({"_id": pay["_id"]}, {"$set": {"status": "rejected"}})
    await query.answer("Rejected")
    if query.message.caption:
        await query.message.edit_caption("❌ Rejected")
    else:
        await query.message.edit_text("❌ Rejected")
    try:
        await client.send_message(pay["uid"], "❌ Payment reject hua.")
    except Exception:
        pass


@Client.on_callback_query(filters.regex("^a_users$") & admin_only)
async def users_list(client: Client, query: CallbackQuery):
    await query.answer()
    text = "<b>👥 Last 20 users</b>\n\n"
    async for u in db.users.find().sort("joined", -1).limit(20):
        text += f"<code>{u['_id']}</code> {u.get('plan_type')} {human_left(u.get('expiry'))}\n"
    await query.message.edit_text(
        text, reply_markup=InlineKeyboardMarkup([[B("⬅️ Back", callback_data="admin")]]),
        parse_mode=ParseMode.HTML,
    )


@Client.on_callback_query(filters.regex("^a_(upi|qr|wm|cap|join|plans|ban|unban|grant|revoke|cast)$")
                         & admin_only)
async def prompt(client: Client, query: CallbackQuery):
    key = query.data[2:]
    state.set_state(query.from_user.id, "a_" + key)
    await query.answer()
    await query.message.edit_text(
        PROMPTS.get(key, "Bhejo"),
        reply_markup=InlineKeyboardMarkup([[B("⬅️ Back", callback_data="admin")]]),
        parse_mode=ParseMode.HTML,
    )


@Client.on_message(filters.private & filters.photo & admin_only)
async def admin_photo(client: Client, message: Message):
    st = state.get_state(message.from_user.id)
    if st and st["name"] == "a_qr":
        await db.set_setting("qr", message.photo.file_id)
        state.clear(message.from_user.id)
        await message.reply_text("✅ QR set")


@Client.on_message(filters.private & filters.text & admin_only)
async def admin_text(client: Client, message: Message):
    st = state.get_state(message.from_user.id)
    if not st or not st["name"].startswith("a_"):
        return

    name = st["name"]

    if name == "a_cast":
        sent = failed = 0
        async for u in db.users.find():
            try:
                await message.copy(u["_id"])
                sent += 1
            except Exception:
                failed += 1
        state.clear(message.from_user.id)
        return await message.reply_text(f"📢 Sent {sent} • Failed {failed}")

    if name == "a_upi":
        await db.set_setting("upi", message.text.strip())
        state.clear(message.from_user.id)
        return await message.reply_text("✅ UPI updated")

    if name == "a_wm":
        await db.set_setting("watermark", message.text.strip())
        state.clear(message.from_user.id)
        return await message.reply_text("✅ Watermark updated")

    if name == "a_cap":
        await db.set_setting("caption_template", message.text.strip())
        state.clear(message.from_user.id)
        return await message.reply_text("✅ Caption updated")

    if name == "a_join":
        try:
            await user.join_chat(message.text.strip())
            state.clear(message.from_user.id)
            return await message.reply_text("✅ Userbot joined")
        except Exception as exc:
            return await message.reply_text(f"❌ {exc}")

    if name == "a_plans":
        parts = message.text.split()
        if len(parts) != 2 or not parts[0].isdigit() or not parts[1].isdigit():
            return await message.reply_text("Format: <days> <price>")
        settings = await db.get_settings()
        plans = settings.get("plans", {})
        plans[parts[0]] = int(parts[1])
        await db.set_setting("plans", plans)
        state.clear(message.from_user.id)
        return await message.reply_text("✅ Plan updated")

    if name in ("a_ban", "a_unban", "a_revoke"):
        value = message.text.strip()
        if not value.isdigit():
            return await message.reply_text("UID bhejo")
        uid = int(value)
        if name == "a_ban":
            await db.set_user(uid, banned=True)
        elif name == "a_unban":
            await db.set_user(uid, banned=False)
        else:
            await db.revoke(uid)
        state.clear(message.from_user.id)
        return await message.reply_text("✅ Done")

    if name == "a_grant":
        parts = message.text.split()
        if len(parts) != 2 or not parts[0].isdigit() or not parts[1].isdigit():
            return await message.reply_text("Format: <uid> <days>")
        await db.grant(int(parts[0]), int(parts[1]))
        state.clear(message.from_user.id)
        return await message.reply_text("🎁 Granted")
