from pyrogram import Client, filters
from pyrogram.enums import ParseMode
from pyrogram.types import CallbackQuery, Message

from utils import kb

HELP = """<b>❓ FULL HELP</b>

<b>1) Login</b>
/start → 🔐 Login. Bina login kuch nahi hoga.

<b>2) Plan</b>
👑 Plans → plan chuno → UPI QR se pay → ✅ Paid → screenshot + UTR. Admin approve karega.

<b>3) Destination</b>
📍 Destination → "Mera Private Chat" ya Channel/Group (ID/link). Forum topic ke liye topic ID bhi.
⚠️ Userbot us channel me admin hona chahiye.

<b>4) Restricted video</b>
🎬 Download → restricted chat ka message link bhejo (t.me/c/1234/56).

<b>5) Per-job options</b>
✏️ Rename, 📝 Caption, 💧 Watermark, 🖼 Thumbnail.
Defaults: /setrename /setcaption /setwatermark /setthumb

<b>6) Bulk copy</b>
📦 Bulk Copy → channel → start ID → end ID → confirm.

<b>7) Text / PDF / Audio</b>
Koi bhi media link bhejo, type detect ho jayega.

<b>8) Transfer</b>
🔁 Transfer → receiver UID → din. Lifetime transfer nahi hota.

<b>9) Admin</b>
/admin — stats, pending, users, broadcast, UPI, QR, watermark, plans, ban, grant, join.

<b>10) Limits</b>
2GB tak bot se, usse bada userbot se. Ek time pe 1 job.

<b>Commands</b>
/start /help /plans /setdest /transfer /admin /ping /cancel

<b>Problem?</b> Admin se contact karo."""


@Client.on_message(filters.command("help"))
async def help_cmd(client: Client, message: Message):
    await message.reply_text(HELP, reply_markup=kb.back_kb(), parse_mode=ParseMode.HTML)


@Client.on_callback_query(filters.regex("^help$"))
async def help_cb(client: Client, query: CallbackQuery):
    await query.answer()
    await query.message.edit_text(HELP, reply_markup=kb.back_kb(), parse_mode=ParseMode.HTML)
