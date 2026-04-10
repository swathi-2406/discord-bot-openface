# Discord Community Bot + WebSocket Server

A Discord bot that logs every message (username, timestamp, content) to a local SQLite database and broadcasts them in real time to connected clients via WebSocket.

---

## Features

- Saves every guild message to SQLite with username, user ID, channel, guild, content, and UTC timestamp
- WebSocket server broadcasts new messages live to all connected clients
- New WebSocket clients receive the last 50 messages on connect
- Tracks message edits and broadcasts them too
- Includes a ready-to-use browser dashboard (`dashboard.html`)
- Auto-reconnects the dashboard if the WebSocket drops

---

## Project Structure

```
discord-bot/
├── bot.py           # Entry point — Discord client + asyncio orchestration
├── db.py            # Async SQLite layer (aiosqlite)
├── ws_server.py     # WebSocket broadcast server (websockets)
├── dashboard.html   # Browser dashboard — connects to WS and shows live feed
├── requirements.txt # Python dependencies
├── .env.example     # Environment variable template
└── README.md
```

---

## Requirements

- Python 3.11+
- A Discord bot token ([Discord Developer Portal](https://discord.com/developers/applications))

---

## Setup

### 1. Clone / download the project

```bash
cd discord-bot
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv venv
source venv/bin/activate        # macOS / Linux
venv\Scripts\activate           # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure your bot token

```bash
cp .env.example .env
```

Open `.env` and paste your token:

```
DISCORD_TOKEN=your_bot_token_here
```

### 5. Enable required intents in the Discord Developer Portal

Go to your application → **Bot** tab and enable:

- **Message Content Intent**
- **Server Members Intent** (optional, for member info)

### 6. Invite the bot to your server

In the Developer Portal go to **OAuth2 → URL Generator**, select:
- Scopes: `bot`
- Bot permissions: `Read Messages / View Channels`

Copy the generated URL, open it in a browser, and add the bot to your server.

### 7. Run the bot

```bash
python bot.py
```

You should see:

```
[DB] Initialized messages.db
[WS] Server listening on ws://localhost:8765
[Bot] Logged in as YourBot#1234  |  guilds: ['Your Server']
```

---

## Using the Dashboard

Open `dashboard.html` in any browser while the bot is running. It will:

1. Connect to `ws://localhost:8765`
2. Display the last 50 saved messages immediately
3. Show every new message in real time as it arrives
4. Auto-reconnect every 3 seconds if the connection drops

> To expose the dashboard publicly, consider serving it via a simple HTTP server:
> ```bash
> python -m http.server 3000
> ```
> Then open `http://localhost:3000/dashboard.html`

---

## WebSocket Message Format

All WebSocket messages are JSON with a `type` field.

**On connect — history payload:**
```json
{
  "type": "history",
  "data": [
    {
      "message_id": "1234567890",
      "username": "alice#0000",
      "user_id": "987654321",
      "guild": "My Server",
      "channel": "general",
      "content": "Hello!",
      "timestamp": "2025-04-10T12:00:00+00:00"
    }
  ]
}
```

**Live message:**
```json
{
  "type": "message",
  "data": { ...same fields as above... }
}
```

**Edited message:**
```json
{
  "type": "message",
  "data": {
    "event": "edit",
    "message_id": "1234567890",
    "username": "alice#0000",
    "channel": "general",
    "content": "Hello (edited)!",
    "timestamp": "2025-04-10T12:01:00+00:00"
  }
}
```

---

## Database Schema

File: `messages.db` (created automatically on first run)

| Column       | Type    | Description                        |
|--------------|---------|------------------------------------|
| `id`         | INTEGER | Auto-increment primary key         |
| `message_id` | TEXT    | Discord snowflake ID (unique)      |
| `username`   | TEXT    | Author tag e.g. `alice#0000`       |
| `user_id`    | TEXT    | Discord user ID                    |
| `guild`      | TEXT    | Server name (or `DM`)              |
| `channel`    | TEXT    | Channel name                       |
| `content`    | TEXT    | Raw message text                   |
| `timestamp`  | TEXT    | ISO 8601 UTC timestamp             |
| `created_at` | TEXT    | Row insertion time                 |

---

## Configuration

| Variable         | File        | Default              | Description              |
|------------------|-------------|----------------------|--------------------------|
| `DISCORD_TOKEN`  | `.env`      | —                    | Your bot token (required)|
| `WS_HOST`        | `ws_server.py` | `localhost`       | WebSocket bind address   |
| `WS_PORT`        | `ws_server.py` | `8765`            | WebSocket port           |
| `DB_PATH`        | `db.py`     | `messages.db`        | SQLite file path         |

---

## Extending the Bot

**Add a command prefix / slash commands** — integrate `discord.ext.commands` or `discord.app_commands` in `bot.py`.

**Filter by channel** — add a channel allowlist check at the top of `on_message`.

**Add authentication to WebSocket** — check a secret token in `_handler` before registering a client.

**Deploy to a server** — use `systemd`, `pm2`, or Docker. Remember to set `WS_HOST = "0.0.0.0"` if you want external WebSocket access.

---

## License

MIT — free to use, modify, and distribute.
