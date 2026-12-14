import os
import tempfile
from pathlib import Path

import pytest

TEMP_DIR = tempfile.mkdtemp(prefix="careercopilot-test-")
os.environ["DATABASE_URL"] = f"sqlite:///{Path(TEMP_DIR) / 'test.db'}"
os.environ["DEMO_MODE"] = "true"


@pytest.fixture(scope="session")
def client():
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def token(client):
    response = client.post("/api/v1/auth/demo", json={"role": "jobseeker"})
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


@pytest.fixture(scope="session")
def auth(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="session")
def admin_auth(client):
    response = client.post("/api/v1/auth/login",
                           json={"email": "demo.admin@careercopilot.dev", "password": "Demo1234!"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture(scope="session")
def resume_id(client, auth):
    response = client.get("/api/v1/resumes", headers=auth)
    assert response.status_code == 200, response.text
    items = response.json()
    assert items, "the demo job seeker should have seeded resumes"
    return items[0]["id"]
