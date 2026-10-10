"""Test the live Backend WebSocket proxy endpoint."""

import os
import json
import asyncio
import websockets

BACKEND_WS_URL = os.getenv(
    "BACKEND_WS_URL",
    "ws://localhost:8000/ws/client?event_id=test-safari&setting=kilimanjaro",
)


async def test_websocket():
    print(f"Connecting to Backend WebSocket proxy at:\n  {BACKEND_WS_URL}")
    try:
        async with websockets.connect(BACKEND_WS_URL) as ws:
            print("Connected successfully to Backend WebSocket proxy!")

            # Send a text message to trigger agent greeting / interaction
            text_message = json.dumps({
                "type": "text",
                "text": "Hello Gemini Safari Guide! Can you tell me what animals we might see today?",
            })
            print(f"Sending message to Agent via Proxy: {text_message}")
            await ws.send(text_message)

            print("Listening for agent streaming response...")
            timeout_counter = 0
            while timeout_counter < 10:
                try:
                    response = await asyncio.wait_for(ws.recv(), timeout=2.0)
                    if isinstance(response, str):
                        print(f"Received Text/Transcript: {response}")
                    elif isinstance(response, bytes):
                        print(f"Received Audio chunk: {len(response)} bytes")
                except asyncio.TimeoutError:
                    print("Waiting for response stream...")
                    timeout_counter += 1
                except websockets.exceptions.ConnectionClosed:
                    print("WebSocket connection closed by server.")
                    break
    except Exception as e:
        print(f"Proxy test note: {e}")


if __name__ == "__main__":
    asyncio.run(test_websocket())
