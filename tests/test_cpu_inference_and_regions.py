"""
Tests verifying Zero-GPU CPU-First Execution & International Multi-Region Support.
"""

from __future__ import annotations

import os
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

from thermosentinel.api.app import app
from thermosentinel.copilot.context_builder import LiveSurveillanceContextBuilder
from thermosentinel.copilot.fenced_rag_validator import FencedRAGValidator
from thermosentinel.copilot.statutory_codex import StatutoryCodex
from thermosentinel.llm.inference_backend import LLMInferenceBackend, detect_runtime_capabilities

client = TestClient(app)


def test_zero_torch_cpu_execution_in_isolated_process():
    """
    CRITICAL ZERO-GPU PROOF:
    Blocks importing `torch` and `transformers` via `sys.meta_path`, then executes
    LLMInferenceBackend, JaisInferenceRunner, SovereignCopilotAgent, and TwoWayVoiceIntercomEngine
    end-to-end on pure CPU.
    """
    script = """
import os, sys, importlib.abc
os.environ["THERMOSENTINEL_LLM_BACKEND"] = "template"
for mod in list(sys.modules):
    if mod == "torch" or mod.startswith("torch.") or mod == "transformers" or mod.startswith("transformers."):
        del sys.modules[mod]

class BlockMLImports(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path, target=None):
        root = fullname.split(".")[0]
        if root in ("torch", "transformers", "cuda", "triton"):
            raise ImportError(f"Blocked {fullname} to verify zero-GPU CPU execution")
        return None

sys.meta_path.insert(0, BlockMLImports())

from thermosentinel.llm.inference_backend import LLMInferenceBackend
from thermosentinel.llm.jais_runner import JaisInferenceRunner
from thermosentinel.copilot.chat_agent import SovereignCopilotAgent
from thermosentinel.llm.voice_intercom import TwoWayVoiceIntercomEngine, VoiceIntercomRequest

backend = LLMInferenceBackend(backend="template")
gen = backend.generate([{"role": "user", "content": "Heat advisory"}], max_tokens=64)
assert gen is None
assert "torch" not in sys.modules

runner = JaisInferenceRunner(backend="template")
jais_res = runner.generate_bilingual_dispatch({
    "site_name": "Rotterdam Logistics",
    "site_id": "SITE-GLB-01",
    "tier": "Warning",
    "wbgt": 33.1,
    "calibrated_p": 0.84,
})
assert jais_res.passed_fenced_gate is True
assert jais_res.device == "cpu"
assert "torch" not in sys.modules

agent = SovereignCopilotAgent(region_key="eu_mediterranean")
chat_res = agent.chat("What hydration break rules apply today?", site_id="SITE-EU-01", region_key="eu_mediterranean")
assert len(chat_res.response_text) > 20
assert chat_res.passed_fenced_gate is True

intercom = TwoWayVoiceIntercomEngine()
voice_res = intercom.process_voice_turn(
    VoiceIntercomRequest(
        speech_transcript="Zone B has 14 workers collapsed at 33.5C WBGT",
        site_id="SITE-US-01",
        region_key="us_southwest",
    )
)
assert voice_res.workers_affected == 14
assert "911" in voice_res.spoken_response_en
assert "torch" not in sys.modules
print("CPU_ZERO_TORCH_VERIFIED")
"""
    env = dict(os.environ)
    env["THERMOSENTINEL_LLM_BACKEND"] = "template"
    proc = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, env=env)
    assert proc.returncode == 0, f"CPU-only verification failed:\nSTDOUT:{proc.stdout}\nSTDERR:{proc.stderr}"
    assert "CPU_ZERO_TORCH_VERIFIED" in proc.stdout


def test_fenced_rag_validator_rejects_ungrounded_numbers_without_wildcard():
    """Verifies arbitrary unverified percentages/numbers are strictly rejected by FencedRAGValidator."""
    ctx = LiveSurveillanceContextBuilder(region_key="us_southwest").build_site_context(site_id="SITE-US-01")
    articles = StatutoryCodex(region_key="us_southwest").search_codex("OSHA heat rest water")
    validator = FencedRAGValidator()

    gt = validator.build_ground_truth_numbers(ctx, articles)
    phantom = next(
        cand for cand in (47.62, 53.71, 61.84, 79.63, 86.41)
        if all(abs(cand - g) > 0.3 for g in gt)
    )

    hallucinated = f"Site telemetry confirms {phantom}% emergency increase across 417 unauthorized stations."
    is_valid, unverified = validator.verify_text(hallucinated, ctx, articles)
    assert is_valid is False
    assert any(abs(val - phantom) < 0.01 for val in unverified)
    assert 417.0 in unverified

    grounded = f"At {ctx.site_name}, live WBGT is {ctx.current_wbgt_c:.1f}°C for {ctx.workforce_size:,} workers."
    ok_valid, ok_unverified = validator.verify_text(grounded, ctx, articles)
    assert ok_valid is True, f"Unexpected unverified numbers: {ok_unverified}"


def test_ollama_backend_invocation_and_graceful_fallback(monkeypatch):
    """Tests Ollama HTTP generation when available and clean fallback when Ollama is offline."""
    import requests as req_mod

    monkeypatch.setenv("THERMOSENTINEL_LLM_BACKEND", "ollama")
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")

    class FakeResponse:
        status_code = 200

        @staticmethod
        def json():
            return {"message": {"content": "OLLAMA_GROUNDED: Enforce shaded rest and hydration."}}

    monkeypatch.setattr(req_mod, "post", lambda *args, **kwargs: FakeResponse())
    backend = LLMInferenceBackend(backend="ollama")
    res = backend.generate([{"role": "user", "content": "Advise"}], max_tokens=64)
    assert res is not None
    assert res.execution_mode == "OLLAMA_LOCAL"
    assert res.used_neural is True
    assert "OLLAMA_GROUNDED" in res.text

    # Simulate Ollama unreachable -> safe empty fallback instead of exception crash
    def _raise(*args, **kwargs):
        raise req_mod.ConnectionError("Ollama down")

    from thermosentinel.llm.jais_runner import JaisInferenceRunner

    monkeypatch.setattr(req_mod, "post", _raise)
    assert backend.generate([{"role": "user", "content": "Advise"}], max_tokens=64) is None
    fallback_runner = JaisInferenceRunner(backend="ollama")
    fallback_res = fallback_runner.generate_bilingual_dispatch(
        {"site_name": "Phoenix Logistics", "site_id": "SITE-US-01", "tier": "Warning", "wbgt": 33.2}
    )
    assert fallback_res.execution_mode in ("CPU_VERIFIED_TEMPLATE", "JAIS_VERIFIED_TEMPLATE")
    assert fallback_res.passed_fenced_gate is True


def test_capabilities_and_regions_endpoints(monkeypatch):
    """Verifies /api/v1/system/capabilities and /api/v1/regions report CPU parity and all 5 regions."""
    monkeypatch.setenv("THERMOSENTINEL_LLM_BACKEND", "template")
    caps_resp = client.get("/api/v1/system/capabilities")
    assert caps_resp.status_code == 200
    caps = caps_resp.json()
    assert caps["service"] == "thermosentinel"
    assert caps["gpu_required"] is False
    assert caps["default_region"] == "global_ilo"
    assert caps["available_region_count"] >= 5

    reg_resp = client.get("/api/v1/regions")
    assert reg_resp.status_code == 200
    reg_data = reg_resp.json()
    assert reg_data["default_region"] == "global_ilo"
    reg_ids = {r["region_id"]: r for r in reg_data["regions"]}
    for expected_id, expected_cur in [
        ("global_ilo", "USD"),
        ("us_southwest", "USD"),
        ("eu_mediterranean", "EUR"),
        ("in_south", "INR"),
        ("ae_dubai", "AED"),
    ]:
        assert expected_id in reg_ids
        assert reg_ids[expected_id]["currency"]["code"] == expected_cur


@pytest.mark.parametrize(
    "region_id,site_id,expected_currency,expected_fhir_marker",
    [
        ("global_ilo", "SITE-GLB-01", "USD", "HL7_INTERNATIONAL"),
        ("us_southwest", "SITE-US-01", "USD", "US_CORE"),
        ("eu_mediterranean", "SITE-EU-01", "EUR", "EHDS"),
        ("in_south", "SITE-TN-01", "INR", "ABDM"),
        ("ae_dubai", "SITE-JA-01", "AED", "NABIDH"),
    ],
)
def test_multi_region_api_end_to_end_parity(region_id, site_id, expected_currency, expected_fhir_marker):
    """Verifies map layers, impact ROI, policy studio, copilot, and FHIR adapt dynamically per jurisdiction."""
    headers = {"X-Role": "surveillance_officer"}

    # Map layers
    map_r = client.get(f"/api/v1/map/layers?region={region_id}", headers=headers)
    assert map_r.status_code == 200
    map_json = map_r.json()
    assert map_json["region_id"] == region_id
    assert len(map_json["features"]) >= 4

    # Impact calculation
    imp_r = client.post(f"/api/v1/impact/calculate?region={region_id}", json={}, headers={"X-Role": "regulator"})
    assert imp_r.status_code == 200
    imp_json = imp_r.json()
    assert imp_json["region_id"] == region_id
    assert imp_json["currency_code"] == expected_currency
    assert imp_json["central_estimate"]["net_economic_benefit_aed"] > 0

    # Policy studio simulation (fast 100 draws)
    pol_r = client.post(
        f"/api/v1/whatif/policy-studio?region={region_id}",
        json={"cohort_size": 20000, "n_draws": 100, "region_key": region_id},
        headers={"X-Role": "regulator"},
    )
    assert pol_r.status_code == 200
    pol_json = pol_r.json()
    assert pol_json["macro_financial"]["currency_code"] == expected_currency
    assert pol_json["policy_summary"]["target_workforce_size"] == 20000

    # FHIR R4 Clinical Decision Bundle
    fhir_r = client.get(
        f"/api/v1/fhir/clinical-bundle?site_id={site_id}&region={region_id}",
        headers=headers,
    )
    assert fhir_r.status_code == 200
    fhir_json = fhir_r.json()
    sc = fhir_json["statutoryContext"]
    assert sc["regionId"] == region_id
    assert expected_fhir_marker in sc["exchangeProfileTarget"]


def test_bias_correction_and_region_aliases_and_cli_regressions():
    """Verifies international bias correction, region body aliases, capabilities keys, and CLI drift-check."""
    headers = {"X-Role": "surveillance_officer"}

    # 1. Capabilities endpoint reports frontend keys without requiring GPU
    caps = client.get("/api/v1/system/capabilities").json()
    for k in ("active_backend", "gpu_available", "device_label", "llm_mode"):
        assert k in caps

    # 2. International site bias-correction & spatial transfer succeed without 500
    r_bc = client.get("/api/v1/sentinel/bias-correction?site_id=SITE-GLB-01", headers=headers)
    assert r_bc.status_code == 200
    bc = r_bc.json()
    assert bc["metadata"]["region_id"] == "global_ilo"
    assert bc["metadata"]["calibration_source"] == "REGIONAL_TRANSFER_BASELINE"

    r_tr = client.get("/api/v1/sentinel/transfer?region=us_southwest", headers=headers)
    assert r_tr.status_code == 200
    assert r_tr.json()["region_id"] == "us_southwest"
    assert any(s["site_id"] == "SITE-US-01" for s in r_tr.json()["spatial_register"])

    # 3. Endpoints resolve region-native sites & region body aliases seamlessly
    assert client.get("/api/v1/workplace/site-rates?region=us_southwest", headers=headers).json()["site_id"] == "SITE-US-01"
    assert client.get("/api/v1/hazard/compound-assessment?region=us_southwest", headers=headers).json()["geo_id"] == "SITE-US-01"
    assert client.get("/api/v1/renal/screening?region=eu_mediterranean", headers=headers).json()["cohort_summary"]["site_id"] == "SITE-EU-01"
    r_dec = client.get("/api/v1/spatial/deconvolve?clinic_district=PHX-WEST&case_count=45", headers=headers)
    assert r_dec.status_code == 200 and r_dec.json()["region_id"] == "us_southwest"

    r_ps = client.post(
        "/api/v1/whatif/policy-studio",
        json={"region": "us_southwest", "workforce": 35000, "monte_carlo_draws": 100},
        headers={"X-Role": "regulator"},
    )
    assert r_ps.status_code == 200
    assert r_ps.json()["policy_summary"]["region_id"] == "us_southwest"
    assert r_ps.json()["policy_summary"]["target_workforce_size"] == 35000

    r_chat = client.post(
        "/api/v1/copilot/chat",
        json={"query": "What heat rules apply?", "region": "us_southwest"},
        headers=headers,
    )
    assert r_chat.status_code == 200
    assert r_chat.json()["region_id"] == "us_southwest"
    assert r_chat.json()["site_id"] == "SITE-US-01"

    # 4. CLI drift-check & policy-studio --region succeed cleanly
    drift_proc = subprocess.run(
        [sys.executable, "-m", "thermosentinel", "drift-check"],
        capture_output=True,
        text=True,
    )
    assert drift_proc.returncode == 0, drift_proc.stderr

    ps_proc = subprocess.run(
        [sys.executable, "-m", "thermosentinel", "policy-studio", "--region", "us_southwest", "--draws", "100"],
        capture_output=True,
        text=True,
    )
    assert ps_proc.returncode == 0, ps_proc.stderr
    assert "USD" in ps_proc.stdout


def test_ui_consolidated_to_seven_top_sections(tmp_path):
    """Verifies web dashboard is consolidated to 7 top-level sections with routed subviews."""
    import re
    from fastapi.testclient import TestClient
    from thermosentinel.api.app import app

    client = TestClient(app)
    html = client.get("/").text
    app_js = client.get("/static/app.js").text

    nav_tabs = re.findall(r'<button class="nav-item[^"]*" data-tab="([^"]+)"', html)
    assert nav_tabs == ["map", "inbox", "sentinel", "phs", "copilot", "policystudio", "health"]

    top_views = re.findall(r'<div id="(view-[a-z0-9_-]+)" class="tab-content', html)
    assert top_views == ["view-map", "view-inbox", "view-sentinel", "view-phs", "view-copilot", "view-policystudio", "view-health"]

    assert 'id="legacyNavContainer"' not in html
    assert 'id="zeroMockModal"' not in html

    scenarios = client.get("/api/v1/demo/scenarios").json()
    for beat in scenarios["story_beats"]:
        assert f'{beat["tab"]}:' in app_js

    styles_css = client.get("/static/styles.css").text
    assert "--ink: #000000;" in styles_css
    assert "--paper: #FFFFFF;" in styles_css
    assert "--signal: #FF0000;" in styles_css
    assert "prefers-reduced-motion" in styles_css
    assert "focus-visible" in styles_css
    assert re.findall(r'class="section-index index" aria-hidden="true">(\d+)<', html) == ["01", "02", "03", "04", "05", "06", "07"]


