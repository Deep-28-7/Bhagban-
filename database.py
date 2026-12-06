import datetime as dt

from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import ReturnDocument

from config import ADMIN_IDS, DB_NAME, DEFAULT_UPI, MONGO_URI, PLANS

client = AsyncIOMotorClient(MONGO_URI)
db = client[DB_NAME]

users = db["users"]
payments = db["payments"]
settings = db["settings"]
jobs = db["jobs"]


async def init():
    await users.create_index("_id")
    await payments.create_index("status")
    await payments.create_index("uid")
    await jobs.create_index("created")
    await settings.update_one(
        {"_id": "global"},
        {"$setOnInsert": {
            "upi": DEFAULT_UPI,
            "qr": None,
            "plans": {str(k): v for k, v in PLANS.items()},
            "maintenance": False,
            "caption_template": "",
            "watermark": "@YourChannel",
        }},
        upsert=True,
    )


async def get_settings():
    return await settings.find_one({"_id": "global"}) or {}


async def set_setting(key, value):
    await settings.update_one({"_id": "global"}, {"$set": {key: value}})


async def get_user(uid):
    return await users.find_one({"_id": uid})


async def ensure_user(uid, name, username):
    return await users.find_one_and_update(
        {"_id": uid},
        {"$setOnInsert": {
            "name": name or "",
            "username": username or "",
            "joined": dt.datetime.utcnow(),
            "plan_type": "none",
            "expiry": None,
            "banned": False,
            "dest": None,
            "prefs": {},
            "logged_in": False,
        }},
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )


async def set_user(uid, **data):
    await users.update_one({"_id": uid}, {"$set": data})


async def is_premium(uid):
    if uid in ADMIN_IDS:
        return True
    u = await get_user(uid)
    if not u:
        return False
    if u.get("plan_type") == "lifetime":
        return True
    exp = u.get("expiry")
    return bool(exp and exp > dt.datetime.utcnow())


async def grant(uid, days):
    u = await get_user(uid)
    if not u:
        return False
    if days == 0:
        await users.update_one(
            {"_id": uid}, {"$set": {"plan_type": "lifetime", "expiry": None}}
        )
        return True
    now = dt.datetime.utcnow()
    base = u["expiry"] if u.get("expiry") and u["expiry"] > now else now
    await users.update_one(
        {"_id": uid},
        {"$set": {"plan_type": "days", "expiry": base + dt.timedelta(days=days)}},
    )
    return True


async def revoke(uid):
    await users.update_one(
        {"_id": uid}, {"$set": {"plan_type": "none", "expiry": None}}
    )


async def total_users():
    return await users.count_documents({})


async def premium_users():
    now = dt.datetime.utcnow()
    return await users.count_documents(
        {"$or": [{"plan_type": "lifetime"}, {"expiry": {"$gt": now}}]}
    )


async def pending_payments():
    return await payments.count_documents({"status": "pending"})
