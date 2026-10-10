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

"""Firestore state synchronization helpers for Gemini Safari sessions."""

import os
from typing import Optional, Dict, Any
import firebase_admin
from firebase_admin import credentials, firestore
from dotenv import load_dotenv

load_dotenv()

# Initialize Firebase Admin SDK singleton
if not firebase_admin._apps:
    try:
        firebase_admin.initialize_app()
    except Exception:
        cred = credentials.ApplicationDefault()
        firebase_admin.initialize_app(cred)

firestore_db_id = os.getenv("FIRESTORE_ID", "gemini-safari-db")
try:
    db = firestore.client(database_id=firestore_db_id)
except Exception:
    db = firestore.client()

MEDIA_BUCKET = os.getenv("SAFARI_MEDIA_BUCKET", "storage.googleapis.com/ai-pg-demo-media")


def create_event(event_name: str, event_id: str, event_password: str) -> Dict[str, Any]:
    """Creates a new event document in Cloud Firestore."""
    doc_ref = db.collection("events").document(event_id)
    doc_ref.set({
        "event_name": event_name,
        "event_id": event_id,
        "event_password": event_password,
        "video_source": f"{MEDIA_BUCKET}/gemini-safari-videos/kilimanjaro.mp4",
        "video_speed": 1.0,
        "rewind_requested": False,
        "fast_forward_requested": False,
        "jump_requested": False,
        "show_screen_status": "static",
        "user_name": "",
        "user_picture": "",
        "user_postcard": "",
        "user_postcard_qr": "",
        "popup_status": {
            "is_active": False,
            "current_animal": "",
            "current_description": "",
        },
        "architecture_popup": False,
        "architecture_toggle": False,
        "date_created": firestore.SERVER_TIMESTAMP,
    })

    return {
        "event_id": event_id,
        "event_name": event_name,
        "message": "Event created successfully",
    }


def start_session(event_id: str, user_name: str, starting_setting: str) -> str:
    """Initializes a new safari tour session for a tourist."""
    normalized_setting = starting_setting.lower().strip()
    sources = {
        "kilimanjaro": f"{MEDIA_BUCKET}/gemini-safari-videos/kilimanjaro.mp4",
        "borneo": f"{MEDIA_BUCKET}/gemini-safari-videos/borneo.mp4",
        "greenland": f"{MEDIA_BUCKET}/gemini-safari-videos/greenland.mp4",
    }
    video_source = sources.get(normalized_setting, sources["kilimanjaro"])

    doc_ref = db.collection("events").document(event_id)
    doc_ref.set({
        "user_name": user_name,
        "show_screen_status": "starting",
        "video_source": video_source,
    }, merge=True)

    return f"Started session successfully for {user_name} in {starting_setting}"


def update_showscreen_status(event_id: str, new_status: str) -> str:
    """Updates the display status of the main tourist screen (e.g. 'playing', 'image_capture')."""
    doc_ref = db.collection("events").document(event_id)
    doc_ref.set({"show_screen_status": new_status}, merge=True)
    return f"Showscreen status updated to {new_status}"


def manual_override(event_id: str, request_type: str, new_value: Any) -> str:
    """Manually overrides session parameters (video speed, destination, or show status)."""
    doc_ref = db.collection("events").document(event_id)

    if request_type == "speed":
        doc_ref.set({"video_speed": float(new_value)}, merge=True)
        return f"Video speed updated to {new_value}"
    elif request_type == "video":
        normalized = str(new_value).lower().strip()
        sources = {
            "kilimanjaro": f"{MEDIA_BUCKET}/gemini-safari-videos/kilimanjaro.mp4",
            "borneo": f"{MEDIA_BUCKET}/gemini-safari-videos/borneo.mp4",
            "greenland": f"{MEDIA_BUCKET}/gemini-safari-videos/greenland.mp4",
        }
        source = sources.get(normalized)
        if source:
            doc_ref.set({"video_source": source}, merge=True)
            return f"Video source updated to {new_value}"
        return f"Unknown destination: {new_value}"
    elif request_type == "showscreen":
        doc_ref.set({"show_screen_status": str(new_value)}, merge=True)
        return f"Showscreen status updated to {new_value}"

    return "Invalid request type"


def toggle_architecture(event_id: str, architecture: bool) -> str:
    """Toggles the architecture diagram popup visibility on the user's screen."""
    doc_ref = db.collection("events").document(event_id)
    doc_ref.set({"architecture_toggle": architecture}, merge=True)
    return f"Architecture popup toggle set to {architecture}"


def finish_rewind_request(event_id: str) -> str:
    """Resets the rewind flag after the client video player has executed the rewind."""
    doc_ref = db.collection("events").document(event_id)
    doc_ref.set({"rewind_requested": False}, merge=True)
    return "Rewind flag reset successfully"


def finish_jump(event_id: str) -> str:
    """Resets the jump flag after the client video player has jumped ahead."""
    doc_ref = db.collection("events").document(event_id)
    doc_ref.set({"jump_requested": False}, merge=True)
    return "Jump flag reset successfully"


def finish_fast_forward(event_id: str) -> str:
    """Resets the fast-forward flag after the client video player has skipped ahead."""
    doc_ref = db.collection("events").document(event_id)
    doc_ref.set({"fast_forward_requested": False}, merge=True)
    return "Fast-forward flag reset successfully"


def clear_event_session(event_id: str) -> Dict[str, str]:
    """Resets an event back to the default idle/standby state."""
    doc_ref = db.collection("events").document(event_id)
    doc_ref.set({
        "show_screen_status": "static",
        "video_source": f"{MEDIA_BUCKET}/gemini-safari-videos/kilimanjaro.mp4",
        "video_speed": 1.0,
        "rewind_requested": False,
        "fast_forward_requested": False,
        "jump_requested": False,
        "user_name": "",
        "user_picture": "",
        "user_postcard": "",
        "user_postcard_qr": "",
        "popup_status": {
            "is_active": False,
            "current_animal": "",
            "current_description": "",
        },
        "architecture_popup": False,
        "architecture_toggle": False,
    }, merge=True)

    return {"message": f"Session for event {event_id} cleared successfully"}
