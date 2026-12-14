"""
Tests for Interactive Mock Demo Mode, Virtual Sentinel Simulation, Feed Resilience,
Provenance Transparency, and Security Enforcement.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from thermosentinel.api.app import app

client = TestClient(app)


def test_demo_scenarios_catalog(monkeypatch):
    """Verifies /api/v1/demo/scenarios serves 6 international guided story beats offline."""
    monkeypatch.setenv("THERMOSENTINEL_DEMO_MODE", "true")
    resp = client.get("/api/v1/demo/scenarios")
    assert resp.status_code == 200
    data = resp.json()
    assert data["demo_mode"] is True
    assert data["provenance_badge"] == "DEMO_SIMULATED"
    assert data["total_beats"] == 6
    beats = data["story_beats"]
    assert len(beats) == 6
    beat_regions = {b["region_id"] for b in beats}
    assert {"global_ilo", "us_southwest", "eu_mediterranean", "in_south"}.issubset(beat_regions)
    assert beats[1]["api_action"]["body"]["node_id"] == "SENT-GLB-01"


def test_demo_sentinel_simulate_step_and_ack(monkeypatch):
    """Verifies virtual Sentinel node escalation, status persistence, and ACK lifecycle."""
    monkeypatch.setenv("THERMOSENTINEL_DEMO_MODE", "true")
    headers = {"X-Role": "surveillance_officer"}

    step_resp = client.post(
        "/api/v1/demo/sentinel/simulate-step",
        json={"node_id": "SENT-GLB-01", "target_tier": "Alert"},
        headers=headers,
    )
    assert step_resp.status_code == 200
    step = step_resp.json()
    assert step["source"] == "DEMO_SIMULATED"
    assert step["node_id"] == "SENT-GLB-01"
    assert step["alert_level"] == "Alert"
    assert step["rederived_wbgt_c"] >= 32.0

    nodes_resp = client.get("/api/v1/sentinel/nodes", headers=headers)
    assert nodes_resp.status_code == 200
    nodes = {n["node_id"]: n for n in nodes_resp.json()}
    assert "SENT-GLB-01" in nodes
    assert nodes["SENT-GLB-01"]["current_level"] == "Alert"

    ack_resp = client.post(
        "/api/v1/sentinel/ack",
        json={"node_id": "SENT-GLB-01"},
        headers=headers,
    )
    assert ack_resp.status_code == 200
    assert ack_resp.json()["status"] == "acknowledged"


def test_demo_feed_outage_conformal_widening_and_reset(monkeypatch):
    """Verifies clinical feed dropout triggers DEGRADED_CONFIDENCE & wider conformal CIs, and reset restores baseline."""
    monkeypatch.setenv("THERMOSENTINEL_DEMO_MODE", "true")
    headers = {"X-Role": "surveillance_officer"}

    # Ensure clean baseline before measuring
    reset_init = client.post("/api/v1/demo/reset", headers=headers)
    assert reset_init.status_code == 200

    before_alerts = client.get("/api/v1/alerts?region=global_ilo", headers=headers)
    assert before_alerts.status_code == 200
    before_list = before_alerts.json()["alerts"]
    assert len(before_list) > 0
    before_width = before_list[0]["conformal_interval"][1] - before_list[0]["conformal_interval"][0]

    # Disable clinical feed
    tog_resp = client.post(
        "/api/v1/demo/toggle-feed",
        json={"feed": "clinical", "enabled": False},
        headers=headers,
    )
    assert tog_resp.status_code == 200
    tog = tog_resp.json()
    assert tog["toggled_feed"] == "clinical"
    assert tog["is_enabled"] is False
    assert (tog["after_conformal_interval"][1] - tog["after_conformal_interval"][0]) > (
        tog["before_conformal_interval"][1] - tog["before_conformal_interval"][0]
    )

    after_alerts = client.get("/api/v1/alerts?region=global_ilo", headers=headers)
    assert after_alerts.status_code == 200
    after_list = after_alerts.json()["alerts"]
    after_width = after_list[0]["conformal_interval"][1] - after_list[0]["conformal_interval"][0]
    assert after_width > before_width
    assert after_list[0]["dq_badge"] == "DEGRADED_CONFIDENCE"

    # Reset restores healthy feed and baseline
    reset_resp = client.post("/api/v1/demo/reset", headers=headers)
    assert reset_resp.status_code == 200
    health_resp = client.get("/api/v1/health/feeds")
    assert health_resp.status_code == 200
    clinical_feeds = [f for f in health_resp.json()["feeds"] if "Clinical" in f["source_name"]]
    assert all(f["status"] == "online" for f in clinical_feeds)


def test_demo_live_verify_provenance_honesty_and_disabled_gate(monkeypatch):
    """Verifies live-verify labels offline data honestly and blocks demo mutation when DEMO_MODE=false."""
    import urllib.request

    def _offline(*args, **kwargs):
        raise OSError("Offline environment")

    monkeypatch.setattr(urllib.request, "urlopen", _offline)

    monkeypatch.setenv("THERMOSENTINEL_DEMO_MODE", "true")
    live_demo = client.get("/api/v1/telemetry/live-verify?region=us_southwest")
    assert live_demo.status_code == 200
    d1 = live_demo.json()
    assert d1["provenance"] == "DEMO_SIMULATED"
    assert d1["is_live_query"] is False
    assert d1["region_id"] == "us_southwest"

    monkeypatch.setenv("THERMOSENTINEL_DEMO_MODE", "false")
    live_prod = client.get("/api/v1/telemetry/live-verify?region=us_southwest")
    assert live_prod.status_code == 200
    assert live_prod.json()["provenance"] == "OFFLINE_CLIMATE_BASELINE"

    blocked_step = client.post(
        "/api/v1/demo/sentinel/simulate-step",
        json={"node_id": "SENT-GLB-01"},
        headers={"X-Role": "surveillance_officer"},
    )
    assert blocked_step.status_code == 403

    blocked_reset = client.post(
        "/api/v1/demo/reset",
        headers={"X-Role": "surveillance_officer"},
    )
    assert blocked_reset.status_code == 403


def test_security_sentinel_hmac_key_and_rbac_controls(monkeypatch):
    """
    Verifies:
    1. Configured THERMOSENTINEL_SENTINEL_KEY rejects unauthorized uploads with HTTP 401.
    2. Matching X-Sentinel-Key allows upload cleanly.
    3. Unprivileged `public` role receives HTTP 403 on demo/sentinel mutation routes.
    """
    monkeypatch.setenv("THERMOSENTINEL_DEMO_MODE", "true")
    monkeypatch.setenv("THERMOSENTINEL_SENTINEL_KEY", "unit-test-secret-key-99")

    # Commission a dedicated test node so sequence numbers remain isolated from demo beats
    client.post(
        "/api/v1/sentinel/commission",
        json={
            "node_id": "SENT-KEYTEST-01",
            "site_id": "SITE-GLB-01",
            "latitude": 51.92,
            "longitude": 4.48,
            "accuracy_m": 10.0,
            "method": "gps",
        },
        headers={"X-Role": "surveillance_officer"},
    )

    payload = {
        "node_id": "SENT-KEYTEST-01",
        "seq": 101,
        "ts": "2026-12-14T12:00:00Z",
        "air_temp_c": 38.0,
        "rh_pct": 55.0,
        "globe_temp_c": 44.0,
        "wbgt_est_c": 33.0,
        "ok": {"dht": True, "globe": True, "rssi": -62},
    }

    bad_up = client.post("/api/v1/sentinel/upload", json=payload, headers={"X-Sentinel-Key": "wrong-key"})
    assert bad_up.status_code == 401

    good_up = client.post(
        "/api/v1/sentinel/upload",
        json=payload,
        headers={"X-Sentinel-Key": "unit-test-secret-key-99"},
    )
    assert good_up.status_code == 200
    assert good_up.json()["node_id"] == "SENT-KEYTEST-01"

    pub_headers = {"X-Role": "public"}
    assert client.post("/api/v1/demo/toggle-feed", json={"feed": "clinical", "enabled": False}, headers=pub_headers).status_code == 403
    assert client.post("/api/v1/demo/sentinel/simulate-step", json={"node_id": "SENT-GLB-01"}, headers=pub_headers).status_code == 403
    assert client.post("/api/v1/demo/reset", headers=pub_headers).status_code == 403
    assert client.post("/api/v1/sentinel/test-alert/SENT-GLB-01", headers=pub_headers).status_code == 403
