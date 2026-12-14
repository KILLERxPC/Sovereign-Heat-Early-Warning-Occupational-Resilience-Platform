"""
Automated Prevention Trigger: Municipal Cooling Fleet & EMS Staging Optimizer.
Converts early warnings into region-aware staging plans across any configured
RegionProfile: mobile cooling buses, misting trailers, hydration, and EMS standby.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

from thermosentinel.regions.registry import RegionProfile, get_region_profile, get_region_registry


@dataclass(frozen=True)
class MunicipalDepot:
    """Municipal maintenance and emergency equipment staging depot."""
    depot_id: str
    name: str
    latitude: float
    longitude: float
    available_cooling_buses: int
    available_misting_trailers: int
    water_tanker_capacity_tons: float


@dataclass
class DispatchRequest:
    """Operational trigger request generated from an active alert."""
    alert_id: str
    site_id: str
    site_name: str
    district: str
    latitude: float
    longitude: float
    workforce_size: int
    predicted_wbgt_peak: float
    risk_tier: str  # Watch, Warning, Alert
    deployment_date: str  # YYYY-MM-DD
    target_start_time_utc: str = "07:00"
    target_end_time_utc: str = "15:00"
    region_key: Optional[str] = None


@dataclass
class StagingAllocation:
    """Allocated resource deployment from a specific municipal depot."""
    depot_id: str
    depot_name: str
    distance_km: float
    cooling_buses_assigned: int
    misting_trailers_assigned: int
    potable_water_tons: float
    electrolyte_sachets: int
    transit_duration_minutes: int


@dataclass
class DispatchPlan:
    """Complete municipal and emergency services dispatch plan."""
    plan_id: str
    alert_id: str
    site_id: str
    generated_at_utc: str
    allocations: List[StagingAllocation]
    total_cooling_buses: int
    total_misting_trailers: int
    total_water_tons: float
    total_electrolyte_sachets: int
    emergency_ambulance_standby: bool
    emergency_staging_coordinates: Tuple[float, float]
    estimated_mobilization_cost: float
    currency_code: str
    currency_symbol: str
    emergency_service_name: str
    operational_priority: str  # Standard, High, Immediate
    region_id: str = "global_ilo"

    @property
    def dcas_ambulance_standby(self) -> bool:
        return self.emergency_ambulance_standby

    @property
    def dcas_staging_coordinates(self) -> Tuple[float, float]:
        return self.emergency_staging_coordinates

    @property
    def estimated_mobilization_cost_aed(self) -> float:
        return self.estimated_mobilization_cost


def build_region_depots(region: RegionProfile) -> Dict[str, MunicipalDepot]:
    """Builds MunicipalDepot mapping from a RegionProfile."""
    return {
        d.depot_id: MunicipalDepot(
            depot_id=d.depot_id,
            name=d.name,
            latitude=d.latitude,
            longitude=d.longitude,
            available_cooling_buses=d.available_cooling_buses,
            available_misting_trailers=d.available_misting_trailers,
            water_tanker_capacity_tons=d.water_tanker_capacity_tons,
        )
        for d in region.depots
    }


DUBAI_MUNICIPAL_DEPOTS: Dict[str, MunicipalDepot] = build_region_depots(get_region_profile("ae_dubai"))


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Helper for great-circle distance."""
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    return r * 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


def optimize_municipal_dispatch(
    request: DispatchRequest,
    available_depots: Optional[Dict[str, MunicipalDepot]] = None,
    region_key: Optional[str] = None,
) -> DispatchPlan:
    """
    Matches nearest available municipal/regional depots to a worksite alert,
    scaling cooling buses, misting trailers, potable water, electrolyte sachets,
    EMS standby, and mobilization cost in local currency.
    """
    registry = get_region_registry()
    req_region_key = region_key or request.region_key
    if req_region_key:
        region = registry.get(req_region_key)
    else:
        region = registry.find_region_for_site(request.site_id) or registry.get()

    if available_depots is None:
        available_depots = build_region_depots(region)

    wbgt_danger = region.regulatory.wbgt_danger_c
    wbgt_ext = region.regulatory.wbgt_extreme_caution_c

    if request.predicted_wbgt_peak >= wbgt_danger or request.risk_tier == "Alert":
        bus_ratio = 250
        trailer_ratio = 100
        priority = "Immediate"
        ambulance_standby = True
    elif request.predicted_wbgt_peak >= wbgt_ext or request.risk_tier == "Warning":
        bus_ratio = 350
        trailer_ratio = 150
        priority = "High"
        ambulance_standby = True
    else:
        bus_ratio = 500
        trailer_ratio = 250
        priority = "Standard"
        ambulance_standby = False

    needed_buses = max(1, math.ceil(request.workforce_size / bus_ratio)) if request.workforce_size > 0 else 0
    needed_trailers = max(1, math.ceil(request.workforce_size / trailer_ratio)) if request.workforce_size > 0 else 0

    needed_water_tons = round(request.workforce_size * 0.0035, 2)
    needed_electrolytes = request.workforce_size * 2

    depot_distances = sorted(
        (
            (depot, _haversine_km(depot.latitude, depot.longitude, request.latitude, request.longitude))
            for depot in available_depots.values()
        ),
        key=lambda x: x[1],
    )

    remaining_buses = needed_buses
    remaining_trailers = needed_trailers
    remaining_water = needed_water_tons
    remaining_electrolytes = needed_electrolytes

    allocations: List[StagingAllocation] = []
    for depot, dist in depot_distances:
        if remaining_buses == 0 and remaining_trailers == 0 and remaining_water <= 0.0:
            break

        buses_from_here = min(remaining_buses, depot.available_cooling_buses)
        trailers_from_here = min(remaining_trailers, depot.available_misting_trailers)
        water_from_here = round(min(remaining_water, depot.water_tanker_capacity_tons), 2)
        if needed_water_tons > 0:
            sachets_from_here = min(
                remaining_electrolytes,
                int(round(needed_electrolytes * (water_from_here / needed_water_tons))),
            )
        else:
            sachets_from_here = 0

        transit_mins = int((dist / 40.0) * 60.0) + 15
        allocations.append(
            StagingAllocation(
                depot_id=depot.depot_id,
                depot_name=depot.name,
                distance_km=round(dist, 1),
                cooling_buses_assigned=buses_from_here,
                misting_trailers_assigned=trailers_from_here,
                potable_water_tons=water_from_here,
                electrolyte_sachets=sachets_from_here,
                transit_duration_minutes=transit_mins,
            )
        )

        remaining_buses -= buses_from_here
        remaining_trailers -= trailers_from_here
        remaining_water = max(0.0, round(remaining_water - water_from_here, 2))
        remaining_electrolytes = max(0, remaining_electrolytes - sachets_from_here)

    actual_buses = sum(a.cooling_buses_assigned for a in allocations)
    actual_trailers = sum(a.misting_trailers_assigned for a in allocations)
    actual_water = round(sum(a.potable_water_tons for a in allocations), 2)
    actual_electrolytes = sum(a.electrolyte_sachets for a in allocations)

    econ = region.economic_defaults
    est_cost = (
        (actual_buses * econ.bus_shift_cost)
        + (actual_trailers * econ.trailer_shift_cost)
        + (actual_water * 1000.0 * econ.water_cost_per_liter)
        + (actual_electrolytes * econ.electrolyte_cost_per_sachet)
    )

    ems_coords = (round(request.latitude + 0.0012, 4), round(request.longitude + 0.0012, 4))
    now_utc = datetime.now(timezone.utc)
    plan_id = f"DISPATCH-{request.site_id}-{now_utc.strftime('%Y%m%d%H%M')}"

    return DispatchPlan(
        plan_id=plan_id,
        alert_id=request.alert_id,
        site_id=request.site_id,
        generated_at_utc=now_utc.isoformat(),
        allocations=allocations,
        total_cooling_buses=actual_buses,
        total_misting_trailers=actual_trailers,
        total_water_tons=actual_water if allocations else needed_water_tons,
        total_electrolyte_sachets=actual_electrolytes if allocations else needed_electrolytes,
        emergency_ambulance_standby=ambulance_standby,
        emergency_staging_coordinates=ems_coords,
        estimated_mobilization_cost=round(est_cost, 2),
        currency_code=region.currency.code,
        currency_symbol=region.currency.symbol,
        emergency_service_name=region.emergency_service_name,
        operational_priority=priority,
        region_id=region.region_id,
    )
