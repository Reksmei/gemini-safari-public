# Copyright 2026 Reksmei Arkadiusz-Davidavic

# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at

#    http://apache.org

# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License."""Google Cloud Storage upload and QR code generation utilities."""

import os
import uuid
import io
import base64
import urllib.parse
from typing import Optional
import qrcode
from google.cloud import storage
from dotenv import load_dotenv()

load_dotenv()

storage_client = storage.Client()


class CloudStorageObject:
    """Manages file uploads to Cloud Storage, social share links, and QR code creation."""

    def __init__(
        self,
        request_type: str,
        file_bytes: bytes,
        setting: str = "kilimanjaro",
        content_type: str = "png",
    ):
        self.request_type = request_type
        self.content_type = content_type
        self.setting = setting
        self.image_url = self._upload_to_gcs(file_bytes)
        self.qr_code = self._generate_qr_code(self.social_url)

    def _upload_to_gcs(self, file_bytes: bytes) -> str:
        """Uploads raw image bytes to Google Cloud Storage and returns the public URL."""
        if self.request_type == "user_image":
            bucket_name = os.getenv("USER_IMAGES_BUCKET_NAME", "gemini-safari-user-images")
            file_name = f"user-images/{uuid.uuid4()}.{self.content_type}"
        else:
            bucket_name = os.getenv("GENERATED_IMAGES_BUCKET_NAME", "gemini-safari-generated-images")
            file_name = f"generated-postcards/{uuid.uuid4()}.{self.content_type}"

        bucket = storage_client.bucket(bucket_name)
        blob = bucket.blob(file_name)
        blob.upload_from_string(file_bytes, content_type=f"image/{self.content_type}")

        return f"https://storage.googleapis.com/{bucket_name}/{file_name}"

    
    def _generate_qr_code(self, social_url: str) -> str:
        """Generates a QR code PNG image and returns it as a base64-encoded string."""
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(social_url)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")

        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("utf-8")
