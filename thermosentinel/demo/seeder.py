"""
Deterministic Multi-Region Demo Seeder & Virtual Sentinel Simulator.

Enables self-contained offline demos for every configured jurisdiction without
requiring a GPU, external API connectivity, or manual data backfill scripts.
"""

from __future__ import annotations

import logging
import math
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from thermosentinel.demo.scenarios import is_demo_mode
from thermosentinel.detection.l5_policy import AlertSeverity, ThermoSentinelAlert
from thermosentinel.models.canonical import SentinelCommission, SentinelUpload
from thermosentinel.regions.registry import RegionProfile, get_region_profile, get_region_registry

logger = logging.getLogger(__name__)


# Progression stages for interactive sensor spike simulation
SENSOR_ESCALATION_STAGES = [
    {"tier": "Normal", "air_temp_c": 28.4, "rh_pct": 48.0, "globe_temp_c": 31.2, "wbgt_est_c": 26.8},
    {"tier": "Watch", "air_temp_c": 33.6, "rh_pct": 54.0, "globe_temp_c": 38.5, "wbgt_est_c": 29.8},
    {"tier": "Warning", "air_temp_c": 37.8, "rh_pct": 58.0, "globe_temp_c": 44.2, "wbgt_est_c": 32.6},
    {"tier": "Alert", "air_temp_c": 42.1, "rh_pct": 63.0, "globe_temp_c": 50.4, "wbgt_est_c": 34.8},
]

VIRTUAL_SENTINEL_SPECS: List[Dict[str, Any]] = [
    {"node_id": "SENT-GLB-01", "region_id": "global_ilo", "default_stage": 2},
    {"node_id": "SENT-US-01", "region_id": "us_southwest", "default_stage": 2},
    {"node_id": "SENT-EU-01", "region_id": "eu_mediterranean", "default_stage": 1},
    {"node_id": "SENT-TN-01", "region_id": "in_south", "default_stage": 2},
    {"node_id": "SENT-001", "region_id": "ae_dubai", "default_stage": 2},
]


class DemoStateManager:
    """Manages ephemeral interactive demo fixtures across regions and virtual Sentinel nodes."""

    def __init__(self):
        self._node_stage_idx: Dict[str, int] = {}
        self._node_seq: Dict[str, int] = {}
        self._seeded_engine_ids: set[int] = set()

    def ensure_virtual_nodes_seeded(self, sentinel_engine: Any) -> int:
        """
        Registers one virtual Sentinel node per region in memory (without
        overwriting user-commissioned persisted nodes on disk).
        """
        if not is_demo_mode():
            return 0
        eng_id = id(sentinel_engine)
        registry = get_region_registry()
        seeded = 0

        existing_nodes = {n.node_id for n in sentinel_engine.get_all_nodes()}
        for spec in VIRTUAL_SENTINEL_SPECS:
            nid = spec["node_id"]
            if nid in existing_nodes:
                continue
            try:
                prof = registry.get(spec["region_id"])
            except Exception:
                continue
            site = prof.default_site
            comm = SentinelCommission(
                node_id=nid,
                site_id=site.id,
                latitude=site.lat,
                longitude=site.lon,
                accuracy_m=8.0,
                method="demo_simulated",
                indoor_mode=False,
            )
            try:
                sentinel_engine._register_commission_internal(comm, persist=False)
                stage_idx = spec["default_stage"]
                self._node_stage_idx[nid] = stage_idx
                self._upload_virtual_stage(sentinel_engine, nid, stage_idx, jitter=0.05)
                seeded += 1
            except Exception as e:
                logger.warning("Failed seeding virtual sentinel node %s: %s", nid, e)

        self._seeded_engine_ids.add(eng_id)
        return seeded

    def _upload_virtual_stage(
        self,
        sentinel_engine: Any,
        node_id: str,
        stage_idx: int,
        jitter: float = 0.0,
    ) -> Dict[str, Any]:
        stage = SENSOR_ESCALATION_STAGES[stage_idx % len(SENSOR_ESCALATION_STAGES)]
        seq = self._node_seq.get(node_id, 0) + 1
        self._node_seq[node_id] = seq

        # Small deterministic sinusoidal perturbation so multi-step runs never trip stuck-sensor detection
        delta = round(math.sin(seq * 1.7) * 0.12 + jitter, 2)
        air_t = round(stage["air_temp_c"] + delta, 2)
        rh = round(min(94.0, max(15.0, stage["rh_pct"] + delta * 2.0)), 1)
        globe_t = round(stage["globe_temp_c"] + delta * 1.5, 2)
        wbgt_est = round(stage["wbgt_est_c"] + delta, 2)

        upload = SentinelUpload(
            node_id=node_id,
            seq=seq,
            ts=datetime.now(timezone.utc).isoformat(),
            air_temp_c=air_t,
            rh_pct=rh,
            globe_temp_c=globe_t,
            wbgt_est_c=wbgt_est,
            ok={"dht": True, "globe": True, "rssi": -58, "demo_simulated": True},
        )
        resp = sentinel_engine.process_upload(upload)
        return {
            "source": "DEMO_SIMULATED",
            "node_id": node_id,
            "site_id": sentinel_engine.get_node_status(node_id).site_id,
            "seq": seq,
            "stage_name": stage["tier"],
            "air_temp_c": air_t,
            "rh_pct": rh,
            "globe_temp_c": globe_t,
            "rederived_wbgt_c": resp.rederived_wbgt,
            "alert_level": resp.level,
            "valid_until": resp.valid_until,
        }

    def simulate_sentinel_step(
        self,
        sentinel_engine: Any,
        node_id: Optional[str] = None,
        region_key: Optional[str] = None,
        target_tier: Optional[str] = None,
        reset: bool = False,
    ) -> Dict[str, Any]:
        """Advances or jumps a virtual Sentinel node through heat escalation tiers."""
        self.ensure_virtual_nodes_seeded(sentinel_engine)

        if not node_id:
            target_region = get_region_profile(region_key).region_id
            spec = next((s for s in VIRTUAL_SENTINEL_SPECS if s["region_id"] == target_region), VIRTUAL_SENTINEL_SPECS[0])
            node_id = spec["node_id"]

        if reset:
            next_idx = 0
        elif target_tier:
            match_idx = next(
                (i for i, st in enumerate(SENSOR_ESCALATION_STAGES) if st["tier"].lower() == target_tier.lower()),
                None,
            )
            next_idx = match_idx if match_idx is not None else ((self._node_stage_idx.get(node_id, 0) + 1) % len(SENSOR_ESCALATION_STAGES))
        else:
            next_idx = (self._node_stage_idx.get(node_id, 0) + 1) % len(SENSOR_ESCALATION_STAGES)

        self._node_stage_idx[node_id] = next_idx
        return self._upload_virtual_stage(sentinel_engine, node_id, next_idx)

    def get_demo_alerts_for_region(
        self,
        region_key: Optional[str] = None,
        target_date: str = "2025-08-20",
    ) -> List[ThermoSentinelAlert]:
        """
        Synthesizes deterministic, transparent DEMO_SIMULATED alerts for any region
        that lacks Lakehouse Parquet alerts on `target_date`.
        """
        if not is_demo_mode():
            return []

        prof: RegionProfile = get_region_profile(region_key)
        reg_slug = prof.region_id.upper().replace("_", "-")
        primary_site = prof.default_site
        secondary_site = prof.sites[1] if len(prof.sites) > 1 else prof.default_site
        primary_dist = prof.default_district

        return [
            ThermoSentinelAlert(
                alert_id=f"DEMO-{reg_slug}-{target_date.replace('-', '')}-01",
                incident_id=f"INC-DEMO-{reg_slug}-01",
                alert_type="heat_cluster",
                severity=AlertSeverity.ALERT,
                probability=0.912,
                ci_low=0.84,
                ci_high=0.96,
                geo_ids=[primary_site.id, primary_dist.id],
                obs_date=target_date,
                signal_contributions={
                    "wbgt": 0.41,
                    "workplace": 0.29,
                    "clinical": 0.19,
                    "air_quality": 0.06,
                    "otc": 0.05,
                },
                dq_status="DEMO_SIMULATED_HEALTHY",
                owner_role="Site Safety Officer",
                recommended_action=(
                    f"[DEMO_SIMULATED] Activate immediate shaded cooling & electrolyte protocol at "
                    f"{primary_site.name} ({prof.regulatory.primary_statute})."
                ),
            ),
            ThermoSentinelAlert(
                alert_id=f"DEMO-{reg_slug}-{target_date.replace('-', '')}-02",
                incident_id=f"INC-DEMO-{reg_slug}-02",
                alert_type="heat_cluster",
                severity=AlertSeverity.WARNING,
                probability=0.785,
                ci_low=0.71,
                ci_high=0.85,
                geo_ids=[secondary_site.id, secondary_site.district_id],
                obs_date=target_date,
                signal_contributions={
                    "wbgt": 0.36,
                    "air_quality": 0.27,
                    "workplace": 0.22,
                    "clinical": 0.15,
                },
                dq_status="DEMO_SIMULATED_HEALTHY",
                owner_role="Occupational Health Officer",
                recommended_action=(
                    f"[DEMO_SIMULATED] Enforce mandatory hydration breaks and rest shelter rotation at "
                    f"{secondary_site.name}."
                ),
            ),
            ThermoSentinelAlert(
                alert_id=f"DEMO-{reg_slug}-{target_date.replace('-', '')}-03",
                incident_id=f"INC-DEMO-{reg_slug}-03",
                alert_type="respiratory_surge",
                severity=AlertSeverity.WATCH,
                probability=0.582,
                ci_low=0.49,
                ci_high=0.67,
                geo_ids=[primary_dist.id],
                obs_date=target_date,
                signal_contributions={
                    "air_quality": 0.44,
                    "clinical": 0.33,
                    "otc": 0.23,
                },
                dq_status="DEMO_SIMULATED_HEALTHY",
                owner_role="District Surveillance Officer",
                recommended_action=(
                    f"[DEMO_SIMULATED] Maintain particulate/respiratory vigilance watch across {primary_dist.name}."
                ),
            ),
        ]

    def reset_demo_state(
        self,
        sentinel_engine: Any,
        health_service: Any,
    ) -> Dict[str, Any]:
        """Restores all data streams to healthy and resets virtual Sentinel nodes."""
        for feed_key in list(health_service.feed_states.keys()):
            health_service.set_feed_active(feed_key, True)

        self.ensure_virtual_nodes_seeded(sentinel_engine)
        reset_nodes: List[Dict[str, Any]] = []
        for spec in VIRTUAL_SENTINEL_SPECS:
            nid = spec["node_id"]
            if nid in sentinel_engine._node_registry:
                sentinel_engine.clear_test_alert_level(nid)
                self._node_stage_idx[nid] = spec["default_stage"]
                reset_nodes.append(
                    self._upload_virtual_stage(sentinel_engine, nid, spec["default_stage"], jitter=0.03)
                )

        return {
            "status": "DEMO_STATE_RESET",
            "source": "DEMO_SIMULATED",
            "feeds_restored": list(health_service.feed_states.keys()),
            "virtual_nodes_reset": len(reset_nodes),
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        }


_GLOBAL_DEMO_MANAGER: Optional[DemoStateManager] = None


def get_demo_manager() -> DemoStateManager:
    global _GLOBAL_DEMO_MANAGER
    if _GLOBAL_DEMO_MANAGER is None:
        _GLOBAL_DEMO_MANAGER = DemoStateManager()
    return _GLOBAL_DEMO_MANAGER
