import os
import tempfile
from types import SimpleNamespace

_tmp = tempfile.mkdtemp(prefix="dbpilot_test_")
os.environ["DATA_DIR"] = _tmp
os.environ["GROQ_API_KEY"] = ""

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


class FakeLLM:
    """Scripted LLM used ONLY in tests. handler(system, human) -> str."""
    def __init__(self, handler):
        self.handler, self.calls = handler, []

    def invoke(self, messages):
        system, human = messages[0][1], messages[1][1]
        self.calls.append((system, human))
        return SimpleNamespace(content=self.handler(system, human))


@pytest.fixture(scope="session")
def client():
    from app.main import app
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="session")
def demo_ctx(client):
    from app.main import get_ctx
    cid = client.get("/api/connections").json()[0]["id"]
    return cid, get_ctx(cid)
