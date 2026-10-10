# Copyright 2026 Reksmei Arkadiusz-Davidavic

# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at

#    http://apache.org

# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Bi-directional WebSocket streaming proxy routines between Frontend and Agent service."""

import json
from typing import Optional
from fastapi import WebSocket
import websockets


async def upstream_handler(websocket: WebSocket, agent_ws: Optional[websockets.WebSocketClientProtocol] = None):
    """Forwards incoming client PCM audio, JPEG frames, or pings to the Agent WebSocket."""
    try:
        while True:
            message = await websocket.receive()
            if message.get("type") == "websocket.disconnect":
                break

            bytes_data = message.get("bytes")
            text_data = message.get("text")

            if bytes_data and agent_ws:
                await agent_ws.send(bytes_data)
            elif text_data:
                try:
                    payload = json.loads(text_data)
                    # Respond locally to client heartbeat pings
                    if payload.get("type") == "ping":
                        await websocket.send_text(json.dumps({"type": "pong"}))
                    elif agent_ws:
                        await agent_ws.send(text_data)
                except Exception as te:
                    print(f"Proxy upstream text error: {te}")
    except Exception as e:
        print(f"Proxy upstream disconnect: {e}")


async def downstream_handler(
    websocket: WebSocket,
    session_id: str,
    user_id: str,
    agent_ws: Optional[websockets.WebSocketClientProtocol] = None,
):
    """Forwards Agent response audio bytes and transcript JSON events to the Frontend client."""
    try:
        if agent_ws:
            async for msg in agent_ws:
                if isinstance(msg, bytes):
                    await websocket.send_bytes(msg)
                elif isinstance(msg, str):
                    await websocket.send_text(msg)
        else:
            await websocket.send_text(
                json.dumps({"type": "transcript", "text": "Welcome to Gemini Safari!"})
            )
    except Exception as e:
        print(f"Proxy downstream disconnect: {e}")
