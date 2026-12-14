"""
Curated Interactive Demo Story Beats & Scenario Definitions.

Powers the guided scenario walkthrough bar in the web UI and the
`/api/v1/demo/scenarios` endpoint for offline demonstrations across international
jurisdictions and CPU-only deployments.
"""

from __future__ import annotations

import os
from typing import Any, Dict, List


def is_demo_mode() -> bool:
    """Returns True when interactive mock/offline demo mode is enabled."""
    return os.getenv("THERMOSENTINEL_DEMO_MODE", "true").strip().lower() in (
        "1",
        "true",
        "yes",
        "on",
    )


DEMO_STORY_BEATS: List[Dict[str, Any]] = [
    {
        "id": "beat-1-global-overview",
        "step_number": 1,
        "title": "1. Multi-Region Surveillance Launch",
        "subtitle": "Global ILO / ISO 7243 Baseline & Calibrated Risk Layers",
        "region_id": "global_ilo",
        "site_id": "SITE-GLB-01",
        "date": "2025-08-20",
        "tab": "map",
        "api_action": {"method": "GET", "path": "/api/v1/map/layers?region=global_ilo"},
        "talking_points": [
            "Platform defaults to an international ILO / ISO 7243 baseline rather than a single municipality.",
            "Conformal prediction bands quantify uncertainty explicitly across every alert card.",
            "Worksites use exact pins while district clinical layers remain hatched for location confidence.",
        ],
        "expected_outcome": "Interactive map and alert inbox populate immediately offline via deterministic demo fixtures.",
    },
    {
        "id": "beat-2-sentinel-edge",
        "step_number": 2,
        "title": "2. Virtual Sentinel Node Heat Spike",
        "subtitle": "Live On-Site Black-Globe Escalation (Normal -> Warning -> Alert)",
        "region_id": "global_ilo",
        "site_id": "SITE-GLB-01",
        "date": "2025-08-20",
        "tab": "sentinel",
        "api_action": {
            "method": "POST",
            "path": "/api/v1/demo/sentinel/simulate-step",
            "body": {"node_id": "SENT-GLB-01", "target_tier": "Alert"},
        },
        "talking_points": [
            "Virtual ESP32 node streams air temp, RH%, and globe temp through server-side Stull/Bernard WBGT physics.",
            "Server never trusts raw client WBGT estimates — it re-derives thresholds and stamps LED feedback.",
            "Demo telemetry is clearly flagged as DEMO_SIMULATED with monotonic sequence tracking.",
        ],
        "expected_outcome": "Node SENT-GLB-01 escalates to Alert (Red LED) and surfaces live re-derived WBGT.",
    },
    {
        "id": "beat-3-feed-resilience",
        "step_number": 3,
        "title": "3. Sensor Outage & Anti-Fatigue Gating",
        "subtitle": "Conformal Interval Widening Under Clinical Stream Dropout",
        "region_id": "global_ilo",
        "site_id": "SITE-GLB-01",
        "date": "2025-08-20",
        "tab": "health",
        "api_action": {
            "method": "POST",
            "path": "/api/v1/demo/toggle-feed",
            "body": {"feed": "clinical", "enabled": False},
        },
        "talking_points": [
            "Disabling the clinical feed drops composite Data Quality and activates DEGRADED_CONFIDENCE badges.",
            "Split-conformal prediction bounds widen automatically and severity caps prevent false-alarm fatigue.",
            "Click Reset Demo or re-enable Clinical Feed to restore normal multi-signal corroboration.",
        ],
        "expected_outcome": "Clinical stream shows OFFLINE and alert conformal bounds widen transparently.",
    },
    {
        "id": "beat-4-us-osha",
        "step_number": 4,
        "title": "4. Jurisdiction Switch: US Southwest",
        "subtitle": "Maricopa County / Phoenix Logistics ($ USD & US OSHA Standards)",
        "region_id": "us_southwest",
        "site_id": "SITE-US-01",
        "date": "2025-08-20",
        "tab": "employer",
        "api_action": {"method": "GET", "path": "/api/v1/workplace/site-rates?site_id=SITE-US-01"},
        "talking_points": [
            "Switching jurisdiction rebinds map coordinates, worksites, USD cost baselines, and US OSHA / NIOSH rules.",
            "Non-disciplinary Safe-Harbor shield enforces cohort rate reporting (N >= 50) per 1,000 workers.",
        ],
        "expected_outcome": "Map recenters over Phoenix, AZ and site rates display OSHA guidance in USD.",
    },
    {
        "id": "beat-5-cpu-copilot",
        "step_number": 5,
        "title": "5. CPU-Only Zero-Hallucination Copilot",
        "subtitle": "Grounded Action Dossier & Fenced RAG Validation Without GPU",
        "region_id": "eu_mediterranean",
        "site_id": "SITE-EU-01",
        "date": "2025-08-20",
        "tab": "copilot",
        "api_action": {"method": "GET", "path": "/api/v1/system/capabilities"},
        "talking_points": [
            "Runs full epidemiology, ISO 7933 physics, and Fenced Copilot on pure CPU without CUDA or PyTorch.",
            "Every numeric claim emitted by Copilot passes FencedRAGValidator against live telemetry & EUR statutes.",
        ],
        "expected_outcome": "System capability badge reports CPU active backend and grounded EU (RD 4/2023) Action Dossier.",
    },
    {
        "id": "beat-6-policy-dispatch",
        "step_number": 6,
        "title": "6. Counterfactual ROI & Municipal Dispatch",
        "subtitle": "Monte Carlo 90% CI & Multi-Language Crew Broadcast (India South)",
        "region_id": "in_south",
        "site_id": "SITE-TN-01",
        "date": "2025-08-20",
        "tab": "policystudio",
        "api_action": {"method": "GET", "path": "/api/v1/dispatch/optimize?site_id=SITE-TN-01&region=in_south"},
        "talking_points": [
            "Policy Studio computes INR-calibrated hospital admissions averted and 90% confidence intervals.",
            "Frontline dispatches generate Tamil, Hindi, English, Spanish, French, Urdu, and Arabic safety scripts.",
        ],
        "expected_outcome": "Chennai corridor dispatch stages water tankers, misting trailers, and cooling buses in INR.",
    },
]


def get_demo_scenarios() -> Dict[str, Any]:
    """Returns demo mode status and curated interactive story beats."""
    return {
        "demo_mode": is_demo_mode(),
        "provenance_badge": "DEMO_SIMULATED" if is_demo_mode() else "LIVE_PRODUCTION",
        "total_beats": len(DEMO_STORY_BEATS),
        "story_beats": DEMO_STORY_BEATS,
        "available_feeds": ["sentinel", "weather", "air_quality", "clinical", "osha", "openfda", "pharmacy"],
    }
