"""
Municipal Dispatch Manifest & HL7 FHIR R4 Task Exporter.
Converts operational resource staging plans into international FHIR R4 Task
resources and jurisdiction-aware operational command briefs.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from thermosentinel.decision.dispatch_optimizer import DispatchPlan, DispatchRequest
from thermosentinel.regions.registry import get_region_profile, get_region_registry


def format_dispatch_markdown_brief(
    plan: DispatchPlan,
    request: DispatchRequest,
    region_key: Optional[str] = None,
) -> str:
    """Formats the dispatch plan into an executive regional operations briefing."""
    registry = get_region_registry()
    region = registry.get(region_key or plan.region_id) if (region_key or plan.region_id) else (
        registry.find_region_for_site(request.site_id) or get_region_profile()
    )
    curr = plan.currency_code or region.currency.code

    md = [
        f"# {region.region_name} — Operational Dispatch Manifest: {plan.plan_id}",
        f"**Target Site:** {request.site_name} (`{request.site_id}`, {request.district})",
        f"**Operational Priority:** `{plan.operational_priority}` | **Associated Alert:** `{plan.alert_id}`",
        f"**Deployment Window:** {request.deployment_date} ({request.target_start_time_utc} – {request.target_end_time_utc} UTC)",
        "",
        "## 1. Summary of Allocated Prevention Assets",
        f"- **Mobile Cooling Buses:** {plan.total_cooling_buses} units (Air-conditioned shelter capacity for {request.workforce_size} workers)",
        f"- **Misting Fan Trailers:** {plan.total_misting_trailers} high-pressure evaporative cooling units",
        f"- **Chilled Potable Water Supply:** {plan.total_water_tons} Metric Tons ({plan.total_water_tons * 1000:.0f} Liters)",
        f"- **Oral Electrolyte Sachets:** {plan.total_electrolyte_sachets:,} units",
        f"- **{plan.emergency_service_name} Standby:** {'REQUIRED (Pre-positioned at ' + str(plan.emergency_staging_coordinates) + ')' if plan.emergency_ambulance_standby else 'On Routine Dispatch'}",
        f"- **Estimated Mobilization Budget:** {curr} {plan.estimated_mobilization_cost:,.2f}",
        "",
        "## 2. Depot Staging & Mobilization Route Order",
        "| Staging Depot | Distance | Cooling Buses | Misting Trailers | Water Tonnage | Mobilization Time |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]

    for alloc in plan.allocations:
        md.append(
            f"| **{alloc.depot_name}** | {alloc.distance_km} km | {alloc.cooling_buses_assigned} buses | "
            f"{alloc.misting_trailers_assigned} trailers | {alloc.potable_water_tons} tons | ~{alloc.transit_duration_minutes} mins |"
        )

    md.extend([
        "",
        "## 3. Statutory & Regulatory Alignment",
        f"- **Enforcement Basis:** {region.regulatory.primary_statute}",
        f"- **Supervisory Authority:** {region.regulatory.authority_full}",
        f"- **Immediate Field Order:** Stage cooling and hydration units prior to peak solar window ({region.regulatory.midday_break_window}).",
    ])

    return "\n".join(md)


def export_dispatch_fhir_r4_task(
    plan: DispatchPlan,
    request: DispatchRequest,
    region_key: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Converts a dispatch plan into an international HL7 FHIR Release 4 Task resource.
    """
    registry = get_region_registry()
    region = registry.get(region_key or plan.region_id) if (region_key or plan.region_id) else (
        registry.find_region_for_site(request.site_id) or get_region_profile()
    )
    curr = plan.currency_code or region.currency.code

    return {
        "resourceType": "Task",
        "id": plan.plan_id.lower().replace("-", "_"),
        "meta": {
            "profile": [
                "http://hl7.org/fhir/StructureDefinition/Task",
                f"https://thermosentinel.org/fhir/StructureDefinition/{region.regulatory.fhir_profile}-dispatch-task",
            ],
            "lastUpdated": plan.generated_at_utc,
        },
        "identifier": [
            {
                "system": f"https://thermosentinel.org/fhir/{region.region_id}/dispatch",
                "value": plan.plan_id,
            }
        ],
        "basedOn": [
            {
                "reference": f"RiskAssessment/{plan.alert_id.lower()}",
                "display": f"Early Warning Alert {plan.alert_id}",
            }
        ],
        "status": "requested",
        "intent": "order",
        "priority": "stat" if plan.operational_priority == "Immediate" else "urgent",
        "code": {
            "coding": [
                {
                    "system": "http://snomed.info/sct",
                    "code": "410617001",
                    "display": "Preventive intervention (procedure)",
                },
                {
                    "system": "https://thermosentinel.org/fhir/codes/dispatch",
                    "code": "municipal-cooling-dispatch",
                    "display": "Cooling Bus and Hydration Staging",
                },
            ],
            "text": "Mobile Cooling Bus and Hydration Asset Staging",
        },
        "focus": {
            "reference": f"Location/{request.site_id}",
            "display": request.site_name,
        },
        "for": {
            "reference": f"Group/{request.site_id}_workforce",
            "display": f"Frontline Cohort ({request.workforce_size} workers)",
        },
        "executionPeriod": {
            "start": f"{request.deployment_date}T{request.target_start_time_utc}:00Z",
            "end": f"{request.deployment_date}T{request.target_end_time_utc}:00Z",
        },
        "authoredOn": plan.generated_at_utc,
        "requester": {
            "reference": f"Organization/{region.region_id}-health-authority",
            "display": region.regulatory.health_authority,
        },
        "owner": {
            "reference": f"Organization/{region.region_id}-safety-operations",
            "display": region.regulatory.authority_full,
        },
        "note": [
            {
                "text": (
                    f"Automated prevention trigger: Deploy {plan.total_cooling_buses} cooling buses, "
                    f"{plan.total_misting_trailers} misting trailers, and {plan.total_water_tons} tons potable water. "
                    f"EMS ambulance standby ({plan.emergency_service_name}): {plan.emergency_ambulance_standby}."
                )
            }
        ],
        "input": [
            {
                "type": {"text": "cooling-buses-required"},
                "valueInteger": plan.total_cooling_buses,
            },
            {
                "type": {"text": "potable-water-tons"},
                "valueDecimal": plan.total_water_tons,
            },
            {
                "type": {"text": "ems-ambulance-standby"},
                "valueBoolean": plan.emergency_ambulance_standby,
            },
            {
                "type": {"text": f"mobilization-cost-{curr.lower()}"},
                "valueMoney": {
                    "value": plan.estimated_mobilization_cost,
                    "currency": curr,
                },
            },
        ],
    }
