import asyncio

from pyrogram import Client

from config import API_HASH, API_ID


async def main():
    app = Client("gen", api_id=API_ID, api_hash=API_HASH)
    async with app:
        print("\n=== SESSION_STRING START ===")
        print(await app.export_session_string())
        print("=== SESSION_STRING END ===\n")


if __name__ == "__main__":
    asyncio.run(main())
