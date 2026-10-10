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

"""FastAPI service hosting the live Gemini Safari Agent WebSocket endpoint."""

import os
import json
import asyncio
import base64
from uuid import uuid4
import uvicorn
from fastapi import WebSocket
from google.adk.cli.fast_api import get_fast_api_app
from google.adk.runners import Runner, RunConfig
from google.adk.agents import LiveRequestQueue
from google.adk.sessions import InMemorySessionService
from google.genai import types

from agent import root_agent

# Initialize ADK FastAPI application wrapper
app = get_fast_api_app(
    agents_dir=os.path.dirname(os.path.abspath(__file__)),
    web=True,
    a2a=False,
)

_session_service = InMemorySessionService()


@app.get("/health")
def health_check():
    """Health check endpoint for container orchestrators (Cloud Run / GKE)."""
    return {"status": "ok", "service": "gemini-safari-agent"}


@app.api_route("/query", methods=["GET", "POST"])
@app.api_route("/", methods=["GET", "POST"])
async def handle_http_query():
    """Fallback HTTP endpoint."""
    return {"status": "ok", "message": "Gemini Safari Live Agent Service"}


@app.websocket("/ws/live")
@app.websocket("/query")
@app.websocket("/")
@app.websocket("/{path:path}")
async def agent_live_websocket(websocket: WebSocket, path: str = ""):
    """Live bidirectional WebSocket endpoint.

    Ingests interleaved 16kHz PCM audio bytes and JPEG video frames, runs the ADK
    Runner live stream, and broadcasts synthesized 24kHz audio and captions back.
    """
    await websocket.accept()

    # Query parameters forwarded from Backend Proxy
    event_id = websocket.query_params.get("event_id", "default")
    setting = websocket.query_params.get("setting", "kilimanjaro")
    user_name = websocket.query_params.get("user_name", "")

    runner = Runner(agent=root_agent, app_name="gemini-safari", session_service=_session_service)
    live_request_queue = LiveRequestQueue()
    user_id = f"safari-user-{uuid4()}"
    session_id = f"safari-session-{uuid4()}"

    run_config = RunConfig(
        response_modalities=["AUDIO"],
        input_audio_transcription=types.AudioTranscriptionConfig(),
        output_audio_transcription=types.AudioTranscriptionConfig(),
        speech_config=types.SpeechConfig(
            voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name="Puck")
            )
        ),
    )

    try:
        await _session_service.create_session(
            app_name="gemini-safari", user_id=user_id, session_id=session_id
        )
    except Exception as e:
        print(f"Session setup note: {e}")

    async def upstream():
        """Consumes client messages from the WebSocket and pushes to ADK LiveRequestQueue."""
        try:
            while True:
                msg = await websocket.receive()
                if msg.get("type") == "websocket.disconnect":
                    break

                bytes_data = msg.get("bytes")
                text_data = msg.get("text")

                if bytes_data:
                    # Detect JPEG magic bytes (\xff\xd8) for video frames vs 16kHz PCM audio
                    if len(bytes_data) > 2 and bytes_data.startswith(b"\xff\xd8"):
                        live_request_queue.send_realtime(
                            types.Blob(data=bytes_data, mime_type="image/jpeg")
                        )
                    else:
                        live_request_queue.send_realtime(
                            types.Blob(data=bytes_data, mime_type="audio/pcm;rate=16000")
                        )
                elif text_data:
                    try:
                        payload = json.loads(text_data)
                        if payload.get("type") == "ping":
                            await websocket.send_text(json.dumps({"type": "pong"}))
                        elif payload.get("text"):
                            live_request_queue.send_content(
                                types.Content(parts=[types.Part.from_text(text=payload["text"])])
                            )
                    except Exception:
                        pass
        except Exception as e:
            print(f"Agent upstream note: {e}")
        finally:
            live_request_queue.close()

    async def downstream():
        """Consumes ADK Runner events and streams synthesized audio and transcripts to client."""
        try:
            # Inject session context prompt to trigger welcoming speech
            greeting_info = f" The tourist's name is '{user_name}'." if user_name else ""
            live_request_queue.send_content(
                types.Content(parts=[types.Part.from_text(
                    text=(
                        f"[Session Started for Event '{event_id}'] Greet the user warmly and welcome them to Gemini Safari!{greeting_info} "
                        f"The starting location / safari setting for this session is '{setting}'. "
                        f"IMPORTANT: When calling ANY tool (e.g. change_video_speed, trigger_popup, rewind_video, fast_forward_video, jump, change_video), "
                        f"you MUST pass event_id='{event_id}'. Their current location/setting is '{setting}'."
                    )
                )])
            )

            async for event in runner.run_live(
                user_id=user_id,
                session_id=session_id,
                live_request_queue=live_request_queue,
                run_config=run_config,
            ):
                # 1. Interruption: Tell client to flush its audio buffer immediately
                if getattr(event, "interrupted", False):
                    await websocket.send_text(json.dumps({"type": "clear"}))

                # 2. Output transcriptions: Filter internal instructions and tool calls
                if (
                    hasattr(event, "output_transcription")
                    and event.output_transcription
                    and getattr(event.output_transcription, "text", None)
                ):
                    text_val = event.output_transcription.text.strip()
                    if text_val and not (
                        text_val.lower().startswith("instruction:")
                        or "trigger_popup" in text_val
                        or "change_video_speed" in text_val
                        or "get_current_time" in text_val
                        or "wikipedia" in text_val
                    ):
                        await websocket.send_text(
                            json.dumps({
                                "type": "transcript",
                                "speaker": "agent",
                                "text": text_val,
                            })
                        )

                # 3. Audio output chunks: Stream 24kHz raw PCM bytes
                if event.content and event.content.parts:
                    for part in event.content.parts:
                        if part.inline_data and part.inline_data.data:
                            raw_data = part.inline_data.data
                            if isinstance(raw_data, str):
                                try:
                                    raw_data = base64.b64decode(raw_data)
                                except Exception as b64_err:
                                    print(f"Base64 decode note: {b64_err}")
                            if isinstance(raw_data, bytes) and len(raw_data) > 0:
                                await websocket.send_bytes(raw_data)
        except Exception as e:
            print(f"Agent downstream note: {e}")

    # Run upstream and downstream concurrently
    t_up = asyncio.create_task(upstream())
    t_down = asyncio.create_task(downstream())
    done, pending = await asyncio.wait([t_up, t_down], return_when=asyncio.FIRST_COMPLETED)
    for t in pending:
        t.cancel()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8081))
    uvicorn.run("main:app", host="0.0.0.0", port=port)
