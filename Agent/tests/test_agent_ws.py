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

"""Test live WebSocket communication with the Agent service."""

import os
import json
import asyncio
import websockets

AGENT_WS_URL = os.getenv("AGENT_WS_URL", "ws://localhost:8081/ws/live?event_id=test-event&setting=kilimanjaro")


async def test_agent_websocket():
    print(f"Connecting to Agent WebSocket at: {AGENT_WS_URL}")
    try:
        async with websockets.connect(AGENT_WS_URL) as ws:
            print("Connected successfully to Agent WebSocket!")

            # Send a text message
            req = {"text": "Hello Safari Guide!"}
            await ws.send(json.dumps(req))
            print("Sent text prompt to Agent.")

            # Listen for initial responses
            for i in range(5):
                msg = await asyncio.wait_for(ws.recv(), timeout=5.0)
                if isinstance(msg, str):
                    print(f"Received text/transcript [{i}]: {msg}")
                elif isinstance(msg, bytes):
                    print(f"Received PCM audio chunk [{i}]: {len(msg)} bytes")
    except Exception as e:
        print(f"WebSocket test note: {e}")


if __name__ == "__main__":
    asyncio.run(test_agent_websocket())
