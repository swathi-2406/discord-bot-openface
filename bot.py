"""
bot.py — Discord bot entry point
Listens for messages, saves them to SQLite, and broadcasts via WebSocket.

Setup:
    1. Copy .env.example to .env and set DISCORD_TOKEN
    2. pip install -r requirements.txt
    3. python bot.py
"""

import asyncio
import os

import discord
from dotenv import load_dotenv

from db import init_db, save_message
from ws_server import broadcast, start_server

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")
if not TOKEN:
    raise RuntimeError("DISCORD_TOKEN not set in .env")

# ---------------------------------------------------------------------------
# Bot setup
# ---------------------------------------------------------------------------

intents = discord.Intents.default()
intents.message_content = True   # required for reading message text
intents.guilds = True
intents.members = True

bot = discord.Client(intents=intents)


# ---------------------------------------------------------------------------
# Events
# ---------------------------------------------------------------------------

@bot.event
async def on_ready():
    guilds = [g.name for g in bot.guilds]
    print(f"[Bot] Logged in as {bot.user}  |  guilds: {guilds}")


@bot.event
async def on_message(message: discord.Message):
    # Ignore messages from the bot itself
    if message.author.bot:
        return

    # 1 — Persist to SQLite
    row = await save_message(message)
    print(
        f"[MSG] {row['username']} in #{row['channel']} "
        f"@ {row['timestamp']}: {row['content'][:60]}"
    )

    # 2 — Broadcast to WebSocket clients
    await broadcast(row)


@bot.event
async def on_message_edit(before: discord.Message, after: discord.Message):
    """Optional: broadcast edits too."""
    if after.author.bot:
        return
    payload = {
        "event":      "edit",
        "message_id": str(after.id),
        "username":   str(after.author),
        "channel":    str(after.channel),
        "content":    after.content,
        "timestamp":  after.edited_at.isoformat() if after.edited_at else None,
    }
    await broadcast(payload)


# ---------------------------------------------------------------------------
# Main — run DB init, WS server, and bot concurrently
# ---------------------------------------------------------------------------

async def main():
    await init_db()
    ws_server = await start_server()

    try:
        await bot.start(TOKEN)
    finally:
        ws_server.close()
        await ws_server.wait_closed()


if __name__ == "__main__":
    asyncio.run(main())
