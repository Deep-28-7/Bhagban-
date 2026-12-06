import datetime as dt
import re

LINK_RE = re.compile(
    r"(?:https?://)?t\.me/(?:c/(?P<cid>\d+)|(?P<user>[A-Za-z0-9_]{4,32}))/(?P<mid>\d+)"
)
PUBLIC_RE = re.compile(r"(?:https?://)?t\.me/(?:s/)?(?P<user>[A-Za-z0-9_]{4,32})/?")


def parse_msg_link(text):
    m = LINK_RE.search((text or "").strip())
    if not m:
        return None
    mid = int(m.group("mid"))
    if m.group("cid"):
        return int("-100" + m.group("cid")), mid
    return m.group("user"), mid


def parse_chat_link(text):
    t = (text or "").strip()
    if re.fullmatch(r"-?\d+", t):
        return int(t)
    m = PUBLIC_RE.fullmatch(t)
    if m:
        return m.group("user")
    m = LINK_RE.search(t)
    if m:
        if m.group("cid"):
            return int("-100" + m.group("cid"))
        return m.group("user")
    return None


def esc(text):
    return (text or "").replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")


def fmt_size(num):
    for unit in ("B", "KB", "MB", "GB"):
        if num < 1024:
            return f"{num:.1f}{unit}"
        num /= 1024
    return f"{num:.1f}TB"


def human_left(expiry):
    if not expiry:
        return "Lifetime"
    delta = expiry - dt.datetime.utcnow()
    if delta.total_seconds() <= 0:
        return "Expired"
    if delta.days:
        return f"{delta.days}d {delta.seconds // 3600}h"
    return f"{delta.seconds // 3600}h {(delta.seconds % 3600) // 60}m"


def plan_label(days, price):
    return "♾ Lifetime" if int(days) == 0 else f"{days} Din ₹{price}"


def dest_label(dest):
    if not dest:
        return "❌ Set nahi"
    if dest.get("kind") == "pm":
        return "📥 Mera Private Chat"
    if dest.get("kind") == "channel":
        topic = f" • Topic {dest['topic']}" if dest.get("topic") else ""
        return f"📢 <code>{dest['chat']}</code>{topic}"
    return "❌ Unknown"


def bar(pct, width=12):
    filled = int(width * pct / 100)
    return "█" * filled + "░" * (width - filled) + f" {pct}%"
