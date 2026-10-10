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

"""AI souvenir postcard generation using Gemini Flash Image (Nano Banana 2)."""

import os
from typing import Optional
from dotenv import load_dotenv
from fastapi import HTTPException
from google import genai
from google.genai import types
from tenacity import retry, stop_after_attempt, wait_random_exponential

import gcs_utils
from firestore_utils import db

load_dotenv()

# Initialize Google GenAI client
async_client = genai.Client(project=os.getenv("PROJECT_ID"), location="global").aio


@retry(wait=wait_random_exponential(min=2, max=8), stop=stop_after_attempt(3))
async def generate_postcard(event_id: str, setting: str) -> str:
    """Generates a personalized postcard placing the user's uploaded portrait into the safari setting.

    Args:
        event_id: The unique safari event identifier in Firestore.
        setting: The safari location setting ('kilimanjaro', 'greenland', or 'borneo').

    Returns:
        The shareable social URL for the newly generated postcard.
    """
    doc_ref = db.collection("events").document(event_id)
    doc_snap = doc_ref.get()

    if not doc_snap.exists:
        raise HTTPException(status_code=404, detail="Event document not found")

    data = doc_snap.to_dict() or {}
    uploaded_picture = data.get("user_picture", data.get("uploaded_picture", ""))

    if not uploaded_picture:
        raise HTTPException(status_code=400, detail="User portrait image not found for this event")

    user_guardrail = "The user's face must be clearly visible and we should not see the user from behind."
    normalized_setting = setting.lower().strip()

    if normalized_setting == "kilimanjaro":
        image_prompt = (
            f"Immerse the user in the safari jeep driving through the savannas of Kilimanjaro. "
            f"In the background, Mount Kilimanjaro is visible with giraffes and elephants grazing in the distance. "
            f"A warm sunset casts a golden glow over the landscape. "
            f"Include an unintrusive banner text 'GREETINGS FROM KILIMANJARO' in a fun font at the top. {user_guardrail}"
        )
    elif normalized_setting == "greenland":
        image_prompt = (
            f"Immerse the user in the safari vehicle driving across the icy landscapes of Greenland. "
            f"In the background, icebergs, glaciers, and arctic wildlife are visible under a scenic polar sky. "
            f"Include an unintrusive banner text 'GREETINGS FROM GREENLAND' in a fun font at the top. {user_guardrail}"
        )
    elif normalized_setting == "borneo":
        image_prompt = (
            f"Immerse the user in the safari jeep driving through the lush tropical rainforest of Borneo. "
            f"In the background, ancient trees, misty canopy, and rainforest wildlife are visible. "
            f"Include an unintrusive banner text 'GREETINGS FROM BORNEO' in a fun font at the top. {user_guardrail}"
        )
    else:
        image_prompt = f"Immerse the user in the jeep driving through {setting}. {user_guardrail}"

    contents = [
        types.Part(text=image_prompt),
        types.Part.from_uri(file_uri=uploaded_picture, mime_type="image/jpeg"),
    ]

    response = await async_client.models.generate_content(
        model="gemini-3.1-flash-image",
        contents=contents,
        config=types.GenerateContentConfig(
            response_modalities=["IMAGE"],
            image_config=types.ImageConfig(aspect_ratio="4:3"),
        ),
    )

    generated_bytes = None
    if response.candidates and response.candidates[0].content.parts:
        for part in response.candidates[0].content.parts:
            if part.inline_data:
                generated_bytes = (
                    part.inline_data.data
                    if hasattr(part.inline_data, "data")
                    else part.inline_data
                )

    if not generated_bytes:
        raise HTTPException(status_code=500, detail="Failed to generate image bytes from model response")

    image_object = gcs_utils.CloudStorageObject("generated_image", generated_bytes, setting)

    doc_ref.update({
        "user_postcard": image_object.image_url,
        "user_postcard_qr": image_object.qr_code,
    })

    return image_object.image_url
