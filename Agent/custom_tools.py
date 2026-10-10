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

"""Custom Python tools for the Gemini Safari ADK Agent.

These tools are registered with the ADK LlmAgent. Docstrings and type annotations
are automatically parsed by ADK to generate function declarations for Gemini tool calling.
"""

import os
from typing import Optional
import firebase_admin
from firebase_admin import credentials, firestore
from dotenv import load_dotenv

load_dotenv()

_db_client: Optional[firestore.Client] = None

def get_db() -> firestore.Client:
    """Retrieves or initializes the Cloud Firestore client singleton."""
    global _db_client
    if _db_client is not None:
        return _db_client

    if not firebase_admin._apps:
        try:
            firebase_admin.initialize_app()
        except Exception:
            cred = credentials.ApplicationDefault()
            firebase_admin.initialize_app(cred)

    firestore_db_id = os.getenv("FIRESTORE_ID", "gemini-safari-db")
    try:
        _db_client = firestore.client(database_id=firestore_db_id)
    except Exception:
        _db_client = firestore.client()

    return _db_client


def change_video(event_id: str, setting: str) -> str:
    """Changes the active video destination setting on the user's screen.

    Args:
        event_id: The unique identifier for the current safari session.
        setting: The destination setting. Must be 'kilimanjaro', 'greenland', or 'borneo'.

    Returns:
        Status message confirming the video change.
    """
    db = get_db()
    doc_ref = db.collection("events").document(event_id)

    setting_key = setting.lower().strip()
    media_bucket = os.getenv("SAFARI_MEDIA_BUCKET", "storage.googleapis.com/ai-pg-demo-media")
    video_sources = {
        "kilimanjaro": f"{media_bucket}/gemini-safari-videos/kilimanjaro.mp4",
        "greenland": f"{media_bucket}/gemini-safari-videos/greenland.mp4",
        "borneo": f"{media_bucket}/gemini-safari-videos/borneo.mp4",
    }

    if setting_key not in video_sources:
        return "Invalid setting. Please choose 'kilimanjaro', 'greenland', or 'borneo'."

    doc_ref.set({"video_source": video_sources[setting_key]}, merge=True)
    return f"Video source changed successfully to {setting_key.capitalize()}."


def change_video_speed(event_id: str, new_video_speed: float) -> str:
    """Adjusts video playback speed or pauses/resumes video on the user's screen.

    Args:
        event_id: The unique identifier for the current safari session.
        new_video_speed: Speed multiplier between 0.0 and 2.0 (0.0 is paused, 1.0 is normal speed).

    Returns:
        Status message confirming the playback speed change.
    """
    db = get_db()
    doc_ref = db.collection("events").document(event_id)

    if new_video_speed < 0.0 or new_video_speed > 2.0:
        return "Speed must be a float between 0.0 and 2.0."

    doc_ref.set({"video_speed": new_video_speed}, merge=True)
    return f"Video speed updated successfully to {new_video_speed}x."


def trigger_popup(event_id: str, feature_name: str, description: str) -> str:
    """Displays an informational popup modal about an animal or landmark on the screen.

    Args:
        event_id: The unique identifier for the current safari session.
        feature_name: English name of the animal or landmark (e.g., 'African Lion', 'Mount Kilimanjaro').
        description: Concise fact sheet (up to 50 words) researched via Wikipedia (diet, habitat, lifespan).

    Returns:
        Status message confirming the popup trigger.
    """
    db = get_db()
    doc_ref = db.collection("events").document(event_id)

    doc_ref.set({
        "popup_status": {
            "is_active": True,
            "current_animal": feature_name,
            "current_description": description,
        }
    }, merge=True)

    return f"Popup triggered successfully for {feature_name}."


def rewind_video(event_id: str) -> str:
    """Rewinds the current safari video by 10 seconds.

    Args:
        event_id: The unique identifier for the current safari session.

    Returns:
        Status confirmation string.
    """
    db = get_db()
    doc_ref = db.collection("events").document(event_id)
    doc_ref.set({"rewind_requested": True}, merge=True)
    return "Video rewind requested successfully."


def fast_forward_video(event_id: str) -> str:
    """Skips ahead in the safari video by 10 seconds.

    Args:
        event_id: The unique identifier for the current safari session.

    Returns:
        Status confirmation string.
    """
    db = get_db()
    doc_ref = db.collection("events").document(event_id)
    doc_ref.set({"fast_forward_requested": True}, merge=True)
    return "Video fast-forward requested successfully."


def jump(event_id: str) -> str:
    """Jumps ahead in the safari video by 60 seconds (1 minute).

    Args:
        event_id: The unique identifier for the current safari session.

    Returns:
        Status confirmation string.
    """
    db = get_db()
    doc_ref = db.collection("events").document(event_id)
    doc_ref.set({"jump_requested": True}, merge=True)
    return "Video jump requested successfully."
