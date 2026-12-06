import os

from dotenv import load_dotenv

load_dotenv()

API_ID = int(os.getenv("API_ID", "0") or 0)
API_HASH = os.getenv("API_HASH", "")
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
SESSION_STRING = os.getenv("SESSION_STRING", "")

MONGO_URI = os.getenv("MONGO_URI", "")
DB_NAME = os.getenv("DB_NAME", "restriction_bot")

ADMIN_IDS = [int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()]
OWNER_ID = int(os.getenv("OWNER_ID") or (ADMIN_IDS[0] if ADMIN_IDS else 0))
LOG_CHANNEL = int(os.getenv("LOG_CHANNEL") or 0)

PORT = int(os.getenv("PORT", "8080"))
FONT_PATH = os.getenv("FONT_PATH", "assets/font.ttf")
DEFAULT_UPI = os.getenv("DEFAULT_UPI", "owner@upi")

WORK_DIR = "downloads"
MAX_FILE_MB = 2000
MAX_CONCURRENT = int(os.getenv("MAX_CONCURRENT", "1"))

PLANS = {1: 15, 2: 30, 3: 35, 6: 70, 30: 299, 0: 1500}
