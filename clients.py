from pyrogram import Client

from config import API_HASH, API_ID, BOT_TOKEN, SESSION_STRING

bot = Client(
    "restrict_bot",
    api_id=API_ID,
    api_hash=API_HASH,
    bot_token=BOT_TOKEN,
    plugins=dict(root="plugins"),
)

user = Client(
    "restrict_user",
    api_id=API_ID,
    api_hash=API_HASH,
    session_string=SESSION_STRING,
    in_memory=True,
)
