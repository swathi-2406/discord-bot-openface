"""
ws_server.py — WebSocket broadcast server
Runs alongside the Discord bot on ws://localhost:8765.

Clients that connect immediately receive the 50 most recent messages
(as a JSON array), then receive every new message in real time.
"""

import asyncio
import json
import websockets
from websockets.server import WebSocketServerProtocol

from db import fetch_recent

WS_HOST = "localhost"
WS_PORT = 8765

# Global set of connected WebSocket clients
_clients: set[WebSocketServerProtocol] = set()


async def _handler(ws: WebSocketServerProtocol):
    """Register client, send history, then keep alive until disconnect."""
    _clients.add(ws)
    print(f"[WS] Client connected  — total: {len(_clients)}")

    try:
        # Send recent message history on connect
        history = await fetch_recent(50)
        await ws.send(json.dumps({"type": "history", "data": history}))

        # Keep the connection open; we only push, never expect incoming data
        await ws.wait_closed()
    finally:
        _clients.discard(ws)
        print(f"[WS] Client disconnected — total: {len(_clients)}")


async def broadcast(payload: dict):
    """Push a single message dict to every connected client."""
    if not _clients:
        return
    message = json.dumps({"type": "message", "data": payload})
    # Send to all clients concurrently; ignore errors for disconnected ones
    results = await asyncio.gather(
        *[client.send(message) for client in list(_clients)],
        return_exceptions=True,
    )
    for exc in results:
        if isinstance(exc, Exception):
            print(f"[WS] Send error (client likely gone): {exc}")


async def start_server():
    """Start the WebSocket server (called from bot.py)."""
    server = await websockets.serve(_handler, WS_HOST, WS_PORT)
    print(f"[WS] Server listening on ws://{WS_HOST}:{WS_PORT}")
    return server
