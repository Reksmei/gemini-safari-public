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

"""Agent definition and tool registration for Gemini Safari."""

from google.adk.agents import LlmAgent
from google.adk.tools.langchain_tool import LangchainTool
from langchain_community.tools import WikipediaQueryRun
from langchain_community.utilities import WikipediaAPIWrapper

from custom_tools import (
    change_video,
    change_video_speed,
    trigger_popup,
    rewind_video,
    fast_forward_video,
    jump,
)
from agent_instructions import root_agent_instruction


class SafeWikipediaQueryRun(WikipediaQueryRun):
    """Wikipedia query wrapper with defensive error handling."""

    def _run(self, query: str, run_manager=None) -> str:
        try:
            return super()._run(query, run_manager=run_manager)
        except Exception:
            return f"Wikipedia information for '{query}': Safari animal and landmark info."


# Wrap Wikipedia research tool for ADK integration
wikipedia_tool = LangchainTool(
    tool=SafeWikipediaQueryRun(
        api_wrapper=WikipediaAPIWrapper(doc_content_chars_max=1000),
        handle_tool_error=True,
    )
)

# Root agent configured for Gemini Live API bidirectional streaming
root_agent = LlmAgent(
    name="root_agent",
    model="gemini-3.8-live",
    description="Live AI Safari Guide interacting with tourists in real time via speech and vision",
    instruction=root_agent_instruction,
    tools=[
        change_video,
        change_video_speed,
        trigger_popup,
        rewind_video,
        fast_forward_video,
        jump,
        wikipedia_tool,
    ],
)
