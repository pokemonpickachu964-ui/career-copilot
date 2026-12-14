"""The full journey: register -> upload -> ATS -> matches -> roadmap -> simulate -> application."""
from app.services.resume_files import ensure_sample_resumes


def test_end_to_end_journey(client):
    email = "e2e.flow@example.com"
    registered = client.post("/api/v1/auth/register",
                             json={"name": "E2E Flow", "email": email, "password": "Secret123!"})
    assert registered.status_code in (200, 409), registered.text
    if registered.status_code == 200:
        token = registered.json()["access_token"]
    else:
        token = client.post("/api/v1/auth/login", json={"email": email, "password": "Secret123!"}).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 1. upload a real PDF resume
    pdf = ensure_sample_resumes()["aarav_sharma_backend.pdf"]
    upload = client.post(
        "/api/v1/resumes/upload",
        headers=headers,
        files={"file": (pdf.name, pdf.read_bytes(), "application/pdf")},
        data={"consent": "true"},
    )
    assert upload.status_code == 201, upload.text
    body = upload.json()
    resume_id = body["resume_id"]
    assert body["parsed"]["contact"]["email"] == "aarav.sharma@example.com"
    assert "Python" in body["parsed"]["skills"]
    assert body["ats_score"] > 0

    # 2. ATS report with sub-scores and fixes
    report = client.get(f"/api/v1/resumes/{resume_id}/ats-report", headers=headers)
    assert report.status_code == 200, report.text
    data = report.json()
    assert 0 < data["score"] <= 100
    assert set(data["sub_scores"]) == {"keywords", "impact", "verbs", "format", "contact"}
    assert data["ats_text"], "the plain-text ATS view must not be empty"

    # 3. matches, ranked
    matches = client.get("/api/v1/matches", params={"limit": 10}, headers=headers).json()
    assert matches["count"] > 0
    rank_scores = [item["rank_score"] for item in matches["items"]]
    assert rank_scores == sorted(rank_scores, reverse=True), "matches come back ranked"
    assert all(item["match_score"] > 0 for item in matches["items"])
    top_job_id = matches["items"][0]["id"]
    assert matches["items"][0]["matched_skills"]

    # 4. explain
    explain = client.get(f"/api/v1/jobs/{top_job_id}/explain", headers=headers).json()
    assert set(explain["points"]) == {"semantic", "skill", "experience", "education", "location"}

    # 5. roadmap
    roadmap = client.post("/api/v1/gap/roadmap", json={"target_role": "Backend Engineer"}, headers=headers).json()
    assert roadmap["jobs_analysed"] > 0
    assert roadmap["timeline"]

    # 6. simulate
    skills = [item["skill"] for item in roadmap["top_missing_skills"]][:2]
    sim = client.post("/api/v1/gap/simulate", json={"skills": skills}, headers=headers).json()
    assert sim["simulated_avg"] >= sim["baseline_avg"]

    # 7. save an application and move it along the funnel
    saved = client.post("/api/v1/applications", json={"job_id": top_job_id, "status": "saved"}, headers=headers)
    assert saved.status_code == 201, saved.text
    app_id = saved.json()["id"]
    moved = client.patch(f"/api/v1/applications/{app_id}", json={"status": "interview"}, headers=headers)
    assert moved.json()["status"] == "interview"

    analytics = client.get("/api/v1/analytics/me", headers=headers).json()
    assert analytics["applications"]["total"] >= 1
    assert analytics["matches"]["count"] > 0

    # 8. delete everything
    assert client.delete("/api/v1/auth/account", headers=headers).json()["deleted"] is True
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401


def test_upload_requires_consent(client, auth):
    pdf = ensure_sample_resumes()["aarav_sharma_backend.pdf"]
    response = client.post(
        "/api/v1/resumes/upload",
        headers=auth,
        files={"file": (pdf.name, pdf.read_bytes(), "application/pdf")},
        data={"consent": "false"},
    )
    assert response.status_code == 400
    assert set(response.json()) == {"type", "title", "status", "detail"}


def test_upload_rejects_unsupported_type_txt_works(client, auth):
    bad = client.post("/api/v1/resumes/upload", headers=auth,
                      files={"file": ("resume.exe", b"MZ binary", "application/octet-stream")},
                      data={"consent": "true"})
    assert bad.status_code == 400

    txt = b"Test Candidate\ntest@example.com | +91 9000000000\nSKILLS\nPython, SQL\nEXPERIENCE\nAnalyst | X | Jan 2023 - Present\n- Cut report time by 40%.\nEDUCATION\nB.Sc 2022\n"
    good = client.post("/api/v1/resumes/upload", headers=auth,
                       files={"file": ("resume.txt", txt, "text/plain")}, data={"consent": "true"})
    assert good.status_code == 201
    assert "Python" in good.json()["parsed"]["skills"]


def test_image_only_pdf_is_rejected_clearly(client, auth):
    response = client.post("/api/v1/resumes/upload", headers=auth,
                           files={"file": ("scan.pdf", b"%PDF-1.4\n1 0 obj\n<<>>\nstream\n\nendstream\nendobj\ntrailer\n<<>>\n%%EOF", "application/pdf")},
                           data={"consent": "true"})
    assert response.status_code in (400, 422)
    assert "PDF" in response.json()["detail"]
