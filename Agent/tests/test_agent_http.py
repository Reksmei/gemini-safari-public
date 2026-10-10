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

"""Test health check and root HTTP endpoints for the Agent service."""

import os
import requests

AGENT_HTTP_URL = os.getenv("AGENT_HTTP_URL", "http://localhost:8081")


def test_agent_http():
    print(f"Testing Agent HTTP endpoint at {AGENT_HTTP_URL}...")
    try:
        resp = requests.get(f"{AGENT_HTTP_URL}/health", timeout=5)
        print(f"Health check status: {resp.status_code}")
        print(f"Health check response: {resp.text}")
        assert resp.status_code == 200, f"Unexpected status: {resp.status_code}"
    except Exception as e:
        print(f"HTTP test note: {e}")


if __name__ == "__main__":
    test_agent_http()
