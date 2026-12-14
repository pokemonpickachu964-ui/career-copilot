def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["app"] == "careercopilot"
    assert body["status"] == "ok"
    assert isinstance(body["pid"], int)


def test_docs_and_openapi(client):
    assert client.get("/api/openapi.json").status_code == 200
    assert client.get("/api/docs").status_code == 200


def test_metrics_is_public(client):
    body = client.get("/api/metrics").json()
    assert body["jobs"] >= 60
    assert "seed" in body["sources"]


def test_demo_login_versions(client):
    for role in ("jobseeker", "recruiter"):
        response = client.post("/api/v1/auth/demo", json={"role": role})
        assert response.status_code == 200
        assert response.json()["user"]["role"] == role


def test_demo_never_returns_admin(client):
    response = client.post("/api/v1/auth/demo", json={"role": "admin"})
    assert response.status_code == 200
    assert response.json()["user"]["role"] == "jobseeker"


def test_register_login_refresh(client):
    created = client.post("/api/v1/auth/register",
                          json={"name": "Test User", "email": "tester@example.com", "password": "Secret123!"})
    assert created.status_code == 200, created.text
    tokens = created.json()
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert me.json()["email"] == "tester@example.com"

    refreshed = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refreshed.status_code == 200
    assert refreshed.json()["access_token"]

    bad = client.post("/api/v1/auth/login", json={"email": "tester@example.com", "password": "wrong"})
    assert bad.status_code == 401
    assert set(bad.json()) == {"type", "title", "status", "detail"}


def test_jobs_pagination_and_filters(client, auth):
    page = client.get("/api/v1/jobs", params={"page": 1, "page_size": 5}, headers=auth).json()
    assert len(page["items"]) == 5
    assert page["total"] >= 60
    remote = client.get("/api/v1/jobs", params={"remote": "true"}, headers=auth).json()
    assert all(item["is_remote"] for item in remote["items"])
    india = client.get("/api/v1/jobs", params={"country": "India", "page_size": 50}, headers=auth).json()
    assert all(item["country"] == "India" for item in india["items"])


def test_protected_route_needs_token(client):
    assert client.get("/api/v1/matches").status_code == 401


def test_role_checks(client, auth, admin_auth):
    assert client.post("/api/v1/jobs/sync", headers=auth).status_code == 403
    assert client.get("/api/v1/recruiter/jobs", headers=auth).status_code == 403


def test_token_accepted_from_either_header(client, auth):
    token = auth["Authorization"].split(" ", 1)[1]
    by_bearer = client.get("/api/v1/matches/summary", headers={"Authorization": f"Bearer {token}"})
    by_fallback = client.get("/api/v1/matches/summary", headers={"X-Access-Token": token})
    assert by_bearer.status_code == 200
    assert by_fallback.status_code == 200
    assert by_bearer.json() == by_fallback.json()


def test_expired_or_bad_token_is_a_clean_401(client):
    stale = client.get("/api/v1/matches", headers={"Authorization": "Bearer not-a-real-token"})
    assert stale.status_code == 401
    assert set(stale.json()) == {"type", "title", "status", "detail"}
    assert stale.json()["detail"] == "Invalid token"

    missing = client.get("/api/v1/matches")
    assert missing.status_code == 401
    assert missing.json()["detail"] == "Sign in to continue"


def test_jobs_never_return_placeholder_links(client, auth):
    page = client.get("/api/v1/jobs?limit=100", headers=auth).json()
    assert page["items"]
    assert all(item["url"] == "" for item in page["items"] if item["is_sample"])
    assert all("example." not in item["url"] for item in page["items"])


def test_spa_fallback_and_api_404(client):
    """A deep link (no hash) still serves the app; API misses stay JSON 404s."""
    index = client.get("/jobs/12")
    assert index.status_code == 200
    assert "<div id=\"root\"" in index.text
    assert client.get("/favicon.ico").status_code == 200
    api = client.get("/api/v1/nope")
    assert api.status_code == 404
    assert api.headers["content-type"].startswith("application/json")
