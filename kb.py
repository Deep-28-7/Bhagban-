from pyrogram.types import InlineKeyboardButton as B
from pyrogram.types import InlineKeyboardMarkup

from utils.helpers import dest_label, plan_label


def login_kb():
    return InlineKeyboardMarkup(
        [
            [B("🔐 Login / Continue", callback_data="login")],
            [B("❓ Kaise use karein", callback_data="help")],
        ]
    )


def main_kb(admin=False):
    rows = [
        [B("🎬 Download", callback_data="dl"), B("📦 Bulk Copy", callback_data="bulk")],
        [B("📍 Destination", callback_data="dest"), B("⚙️ Settings", callback_data="prefs")],
        [B("👑 Plans", callback_data="plans"), B("🔁 Transfer", callback_data="xfer")],
        [B("👤 Profile", callback_data="profile"), B("❓ Help", callback_data="help")],
    ]
    if admin:
        rows.append([B("👨‍💼 Admin Panel", callback_data="admin")])
    return InlineKeyboardMarkup(rows)


def back_kb(cb="home"):
    return InlineKeyboardMarkup([[B("⬅️ Back", callback_data=cb)]])


def job_kb():
    return InlineKeyboardMarkup(
        [
            [B("✏️ Rename", callback_data="j_rename"), B("📝 Caption", callback_data="j_caption")],
            [B("💧 Watermark", callback_data="j_wm"), B("🖼 Thumbnail", callback_data="j_thumb")],
            [B("📍 Destination", callback_data="dest")],
            [B("🚀 Start Transfer", callback_data="j_start")],
            [B("✖️ Cancel", callback_data="home")],
        ]
    )


def dest_kb(dest):
    rows = [
        [B("📥 Mera Private Chat", callback_data="d_pm")],
        [B("📢 Channel / Group", callback_data="d_ch")],
    ]
    if dest and dest.get("kind") == "channel":
        rows.append([B("💬 Topic ID set karo", callback_data="d_topic")])
    rows.append([B("⬅️ Back", callback_data="home")])
    return InlineKeyboardMarkup(rows)


def plans_kb(plans):
    rows, row = [], []
    for days in sorted(plans, key=lambda x: int(x)):
        row.append(B(plan_label(days, plans[days]), callback_data=f"buy_{days}"))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([B("⬅️ Back", callback_data="home")])
    return InlineKeyboardMarkup(rows)


def preview_text(job):
    return (
        "<b>🎬 Job Preview</b>\n\n"
        f"📦 Type: {job['kind']}\n"
        f"✏️ Rename: {job.get('rename') or '—'}\n"
        f"📝 Caption: {(job.get('caption') or '—')[:60]}\n"
        f"💧 Watermark: {job.get('watermark') or '—'}\n"
        f"🖼 Thumb: {'✅' if job.get('thumb') else '—'}\n"
        f"📍 Destination: {dest_label(job.get('dest'))}"
    )
