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

"""FastAPI Backend Gateway for Gemini Safari.

Serves REST administrative endpoints and acts as a transparent, secure
WebSocket proxy forwarding live audio/vision streams between Frontend and Agent.
"""

import os
import json
import asyncio
from typing import Optional
from urllib.parse import quote
from uuid import uuid4
from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
import websockets

import firestore_utils
import websocket_helper
import nano_banana_utils
import gcs_utils

load_dotenv()

app = FastAPI(title="Gemini Safari Backend Gateway", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class EndSessionPayload(BaseModel):
    event_id: Optional[str] = None


@app.get("/ping")
def ping():
    """Health check endpoint."""
    return {"status": "success", "message": "Gemini Safari Backend is healthy"}


@app.post("/create-event")
def create_event(event_name: str, event_id: str, event_password: str):
    """Creates a new safari event document in Cloud Firestore."""
    return firestore_utils.create_event(event_name, event_id, event_password)


@app.post("/start")
def start_new_session(event_id: str, user_name: str, starting_setting: str):
    """Initiates a new safari tour session for a tourist."""
    return firestore_utils.start_session(event_id, user_name, starting_setting)


@app.post("/showscreen-update")
def update_showscreen(event_id: str, new_status: str):
    """Updates the showscreen state (e.g., 'playing', 'image_capture', 'postcard_generated')."""
    return firestore_utils.update_showscreen_status(event_id, new_status)


@app.post("/manual-override")
def manual_override(event_id: str, request_type: str, new_value: str):
    """Admin endpoint to manually adjust video destination, speed, or show state."""
    return firestore_utils.manual_override(event_id, request_type, new_value)


@app.post("/architecture-popup")
def show_architecture(event_id: str, architecture: bool):
    """Toggles architecture diagram display modal on tourist screen."""
    return firestore_utils.toggle_architecture(event_id, architecture)


@app.post("/finish-video-manipulation")
def finish_video_manipulation(event_id: str, request_type: str):
    """Resets client video control action flags once playback adjusts."""
    if request_type == "rewind":
        return firestore_utils.finish_rewind_request(event_id)
    elif request_type == "jump":
        return firestore_utils.finish_jump(event_id)
    elif request_type == "fast_forward":
        return firestore_utils.finish_fast_forward(event_id)
    else:
        raise HTTPException(status_code=400, detail="Invalid request type")


@app.post("/end")
def end_session(payload: Optional[EndSessionPayload] = None, event_id: Optional[str] = None):
    """Ends current session and resets event back to standby state."""
    target_event_id = (payload and payload.event_id) or event_id
    if not target_event_id:
        raise HTTPException(status_code=400, detail="event_id is required")
    return firestore_utils.clear_event_session(target_event_id)


@app.post("/upload-image")
async def upload_image(event_id: str, file: UploadFile = File(...)):
    """Uploads user portrait image to Google Cloud Storage for souvenir postcard generation."""
    file_bytes = await file.read()
    image = gcs_utils.CloudStorageObject(request_type="user_image", file_bytes=file_bytes)

    doc_ref = firestore_utils.db.collection("events").document(event_id)
    doc_ref.update({"user_picture": image.image_url})

    return {
        "message": f"User portrait uploaded successfully for event {event_id}",
        "user_picture": image.image_url,
    }


@app.post("/generate-postcard")
async def generate_postcard(event_id: str, setting: str):
    """Generates souvenir postcard with Gemini Flash Image and returns shareable URL."""
    return await nano_banana_utils.generate_postcard(event_id, setting)


@app.websocket("/ws/client")
async def client_proxy_endpoint(
    websocket: WebSocket,
    event_id: str,
    setting: Optional[str] = "kilimanjaro",
    user_name: Optional[str] = "",
):
    """Secure bi-directional WebSocket proxy endpoint.

    Receives 16kHz PCM audio and JPEG video frames from the Frontend and proxies
    them upstream to the Agent Service (AGENT_WS_URL). Concurrently relays
    synthesized 24kHz audio bytes, captions, and interruption signals back to client.
    """
    await websocket.accept()
    user_id = f"{event_id}-{uuid4()}"

    effective_setting = setting or "kilimanjaro"
    effective_user_name = user_name or ""
    agent_ws_url = os.getenv("AGENT_WS_URL", "ws://127.0.0.1:8081/ws/live")

    delimiter = "&" if "?" in agent_ws_url else "?"
    target_agent_url = (
        f"{agent_ws_url}{delimiter}event_id={event_id}&setting={effective_setting}&user_name={quote(effective_user_name)}"
    )

    headers = {}
    if "aiplatform.googleapis.com" in agent_ws_url:
        try:
            import google.auth
            import google.auth.transport.requests

            creds, _ = google.auth.default()
            creds.refresh(google.auth.transport.requests.Request())
            headers["Authorization"] = f"Bearer {creds.token}"
            headers["X-Goog-User-Project"] = os.getenv("PROJECT_ID", "")
        except Exception as auth_err:
            print(f"Backend proxy auth note: {auth_err}")

    try:
        async with websockets.connect(target_agent_url, additional_headers=headers) as agent_ws:
            await asyncio.gather(
                websocket_helper.upstream_handler(websocket=websocket, agent_ws=agent_ws),
                websocket_helper.downstream_handler(
                    websocket=websocket,
                    session_id=user_id,
                    user_id=user_id,
                    agent_ws=agent_ws,
                ),
            )
    except Exception as e:
        print(f"Backend proxy to Agent error: {e}")
        await websocket_helper.downstream_handler(
            websocket=websocket,
            session_id=user_id,
            user_id=user_id,
            agent_ws=None,
        )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run("main:app", host="0.0.0.0", port=port)
