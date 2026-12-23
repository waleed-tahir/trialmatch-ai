"""TM-11, TM-14 & TM-15: Decision tracing, API error handling, and backend demo RBAC."""

from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


def test_health_live_endpoint():
    r = client.get("/api/health/live")
    assert r.status_code == 200
    assert r.json()["status"] == "alive"


def test_invalid_doc_id_returns_structured_error_envelope():
    r = client.get("/api/documents/BAD-ID/pdf")
    assert r.status_code == 400
    body = r.json()
    assert body["error_code"] == "INVALID_IDENTIFIER"
    assert "request_id" in body


def test_admin_endpoints_enforce_server_side_demo_rbac():
    # Default (doctor) role rejected with 403
    r_doc = client.get("/api/admin/config")
    assert r_doc.status_code == 403

    r_doc_hdr = client.get("/api/admin/config", headers={"X-Demo-Role": "doctor"})
    assert r_doc_hdr.status_code == 403

    # Admin role allowed
    r_adm = client.get("/api/admin/config", headers={"X-Demo-Role": "admin"})
    assert r_adm.status_code == 200
    assert "rbac_note" in r_adm.json()


def test_match_response_contains_per_criterion_decision_trace(monkeypatch):
    import api.main as api_main

    monkeypatch.setattr(api_main.settings, "data_backend", "memory")
    monkeypatch.setattr(api_main, "_ENGINE", None)
    r = client.post(
        "/api/match",
        json={"nct_id": "NCT05123456", "prefer_mock_trial": True, "force_fallback": True},
    )
    assert r.status_code == 200
    data = r.json()
    first_cr = data["patients"][0]["criteria_results"][0]
    assert len(first_cr["decision_trace"]) >= 2
    assert first_cr["decision_trace"][0]["stage"] == "classifier"
    assert first_cr["decision_trace"][-1]["stage"] == "reconciliation"
