"""
Declarative Region & Jurisdiction Profile Registry.

Loads YAML region specifications from `config/regions/*.yaml`, eliminating
hardcoded city, currency, emergency-service, and statutory assumptions.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Optional
import yaml
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent.parent.parent
REGIONS_DIR = BASE_DIR / "config" / "regions"

DEFAULT_REGION_ID = os.getenv("THERMOSENTINEL_DEFAULT_REGION", "global_ilo")

REGION_ALIASES: Dict[str, str] = {
    "global": "global_ilo",
    "intl": "global_ilo",
    "international": "global_ilo",
    "ilo": "global_ilo",
    "us": "us_southwest",
    "usa": "us_southwest",
    "phoenix": "us_southwest",
    "eu": "eu_mediterranean",
    "europe": "eu_mediterranean",
    "spain": "eu_mediterranean",
    "seville": "eu_mediterranean",
    "india": "in_south",
    "tamilnadu": "in_south",
    "chennai": "in_south",
    "uae": "ae_dubai",
    "dubai": "ae_dubai",
}


class MapBounds(BaseModel):
    lat_min: float
    lat_max: float
    lon_min: float
    lon_max: float
    center_lat: float
    center_lon: float
    radius_km_ring: float = 15.0


class CurrencyConfig(BaseModel):
    code: str = "USD"
    symbol: str = "$"
    locale: str = "en-US"


class RegionEconomicDefaults(BaseModel):
    cost_per_lost_workday: float = 220.0
    severe_case_medical_cost: float = 6500.0
    hourly_inspector_cost: float = 45.0
    bus_shift_cost: float = 450.0
    trailer_shift_cost: float = 160.0
    water_cost_per_liter: float = 0.10
    electrolyte_cost_per_sachet: float = 0.45
    canopy_monthly_per_worker: float = 10.0
    hydration_daily_per_worker: float = 0.85
    split_shift_monthly_per_worker: float = 6.0


class ClimateBaseline(BaseModel):
    mean_temp_c: float = 28.0
    seasonal_amp_c: float = 9.0
    peak_day_of_year: int = 200
    base_rh_pct: float = 48.0
    base_pm25: float = 28.0
    summer_wbgt_fallback: float = 32.5
    winter_dust_elevation: float = 6.0


class JurisdictionRules(BaseModel):
    authority_short: str
    authority_full: str
    health_authority: str
    primary_statute: str
    privacy_statute: str
    fhir_profile: str = "hl7_international"
    midday_break_window: str = "12:00 - 15:00"
    wbgt_caution_c: float = 28.0
    wbgt_extreme_caution_c: float = 30.0
    wbgt_danger_c: float = 32.0
    penalty_summary: str = "Administrative compliance order"
    non_disciplinary_banner: str = (
        "Aggregate data only — prohibited for individual worker monitoring, wage deductions, or disciplinary action."
    )


class DistrictConfig(BaseModel):
    id: str
    name: str
    lat: float
    lon: float
    population: int = 250000
    urban_type: str = "industrial"
    workforce_est: int = 12000
    wbgt_risk_factor: float = 1.0
    pm25_risk_factor: float = 1.0


class SiteConfig(BaseModel):
    id: str
    name: str
    district_id: str
    lat: float
    lon: float
    workforce: int = 1000
    site_type: str = "outdoor_construction"


class DepotConfig(BaseModel):
    depot_id: str
    name: str
    latitude: float
    longitude: float
    available_cooling_buses: int = 12
    available_misting_trailers: int = 20
    water_tanker_capacity_tons: float = 150.0


class ClinicHubConfig(BaseModel):
    clinic_id: str
    name: str
    district_name: str
    latitude: float
    longitude: float


class OpenAQStationConfig(BaseModel):
    location_id: int
    name: str
    lat: float
    lon: float
    pm25_sensor_id: Optional[int] = None


class RegionProfile(BaseModel):
    region_id: str
    region_name: str
    state_name: str
    country_name: str
    country_code: str
    timezone: str = "UTC"
    default_language: str = "en"
    languages: List[str] = Field(default_factory=lambda: ["en"])
    emergency_number: str = "112"
    emergency_service_name: str = "Regional EMS Dispatch"
    currency: CurrencyConfig = Field(default_factory=CurrencyConfig)
    economic_defaults: RegionEconomicDefaults = Field(default_factory=RegionEconomicDefaults)
    climate_baseline: ClimateBaseline = Field(default_factory=ClimateBaseline)
    map_bounds: MapBounds
    regulatory: JurisdictionRules
    districts: List[DistrictConfig]
    sites: List[SiteConfig]
    depots: List[DepotConfig]
    clinic_hubs: List[ClinicHubConfig]
    transit_matrix: Dict[str, Dict[str, float]] = Field(default_factory=dict)
    openaq_stations: List[OpenAQStationConfig] = Field(default_factory=list)

    @property
    def default_site(self) -> SiteConfig:
        return self.sites[0]

    @property
    def default_district(self) -> DistrictConfig:
        return self.districts[0]

    @property
    def default_clinic_hub(self) -> ClinicHubConfig:
        return self.clinic_hubs[0]

    def get_site(self, site_id: str) -> Optional[SiteConfig]:
        for s in self.sites:
            if s.id == site_id:
                return s
        return None

    def get_district(self, district_id: str) -> Optional[DistrictConfig]:
        for d in self.districts:
            if d.id == district_id:
                return d
        return None

    def get_clinic_hub(self, name_or_district: str) -> ClinicHubConfig:
        q = name_or_district.lower()
        for hub in self.clinic_hubs:
            if q in hub.district_name.lower() or q in hub.name.lower() or q == hub.clinic_id.lower():
                return hub
        return self.clinic_hubs[0]

    def to_legacy_dict(self) -> Dict[str, Any]:
        """Returns legacy dict layout used by existing region-config consumers."""
        return {
            "region_id": self.region_id,
            "region_name": self.region_name,
            "state_name": self.state_name,
            "country_code": self.country_code,
            "districts": [d.model_dump() for d in self.districts],
            "sites": [s.model_dump() for s in self.sites],
        }

    def to_summary_dict(self) -> Dict[str, Any]:
        return {
            "region_id": self.region_id,
            "region_name": self.region_name,
            "country_name": self.country_name,
            "country_code": self.country_code,
            "timezone": self.timezone,
            "languages": self.languages,
            "emergency_number": self.emergency_number,
            "emergency_service_name": self.emergency_service_name,
            "currency": self.currency.model_dump(),
            "economic_defaults": self.economic_defaults.model_dump(),
            "climate_baseline": self.climate_baseline.model_dump(),
            "map_bounds": self.map_bounds.model_dump(),
            "regulatory": self.regulatory.model_dump(),
            "default_site_id": self.default_site.id,
            "default_district_id": self.default_district.id,
            "default_clinic_district": self.default_clinic_hub.district_name,
            "sites": [s.model_dump() for s in self.sites],
            "districts": [d.model_dump() for d in self.districts],
            "clinic_hubs": [c.model_dump() for c in self.clinic_hubs],
        }


class RegionRegistry:
    """Loads and caches validated RegionProfile YAML definitions."""

    def __init__(self, regions_dir: Optional[Path] = None):
        self.regions_dir = Path(regions_dir or REGIONS_DIR)
        self._profiles: Dict[str, RegionProfile] = {}
        self.reload()

    def reload(self) -> None:
        self._profiles.clear()
        if not self.regions_dir.exists():
            return
        for yaml_path in sorted(self.regions_dir.glob("*.yaml")):
            data = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
            if not data:
                continue
            profile = RegionProfile(**data)
            self._profiles[profile.region_id] = profile

    def resolve_id(self, region_key: Optional[str] = None) -> str:
        raw = (region_key or os.getenv("THERMOSENTINEL_DEFAULT_REGION", DEFAULT_REGION_ID)).strip().lower()
        if raw in self._profiles:
            return raw
        if raw in REGION_ALIASES and REGION_ALIASES[raw] in self._profiles:
            return REGION_ALIASES[raw]
        raise ValueError(
            f"Unknown region '{region_key}'. Available regions: {sorted(self._profiles.keys())}"
        )

    def get(self, region_key: Optional[str] = None) -> RegionProfile:
        canonical = self.resolve_id(region_key)
        return self._profiles[canonical]

    def find_region_for_site(self, site_id: str) -> Optional[RegionProfile]:
        for profile in self._profiles.values():
            if profile.get_site(site_id) is not None:
                return profile
        return None

    def find_region_for_geo(self, geo_id: str) -> Optional[RegionProfile]:
        for profile in self._profiles.values():
            if profile.get_site(geo_id) is not None or profile.get_district(geo_id) is not None:
                return profile
        return None

    def find_region_for_clinic(self, clinic_or_district: str) -> Optional[RegionProfile]:
        """Resolves matching RegionProfile for a clinic hub name, ID, or district name/ID."""
        q = (clinic_or_district or "").strip().lower()
        if not q:
            return None
        for profile in self._profiles.values():
            if any(
                q in h.district_name.lower() or q in h.name.lower() or q in h.clinic_id.lower()
                for h in profile.clinic_hubs
            ) or any(q in d.id.lower() or q in d.name.lower() for d in profile.districts):
                return profile
        generic_tokens = {"west", "east", "north", "south", "central", "zone", "port", "hub", "city", "area"}
        tokens = [tok for tok in q.replace("-", " ").replace("_", " ").split() if len(tok) >= 3]
        specific_tokens = [t for t in tokens if t not in generic_tokens] or tokens
        best_profile: Optional[RegionProfile] = None
        best_score = 0
        for profile in self._profiles.values():
            score = sum(
                2 if tok in d.id.lower() else 1
                for d in profile.districts
                for tok in specific_tokens
                if tok in d.id.lower() or tok in d.name.lower()
            ) + sum(
                1
                for h in profile.clinic_hubs
                for tok in specific_tokens
                if tok in h.clinic_id.lower() or tok in h.district_name.lower() or tok in h.name.lower()
            )
            if score > best_score:
                best_score = score
                best_profile = profile
        return best_profile

    def list_regions(self) -> List[RegionProfile]:
        return [self._profiles[k] for k in sorted(self._profiles.keys())]

    def as_legacy_profiles(self) -> Dict[str, Dict[str, Any]]:
        out: Dict[str, Dict[str, Any]] = {}
        for rid, profile in self._profiles.items():
            out[rid] = profile.to_legacy_dict()
        # Preserve legacy keys for backwards compatibility
        if "ae_dubai" in out:
            out["uae"] = out["ae_dubai"]
        if "in_south" in out:
            out["tamilnadu"] = out["in_south"]
        return out


_REGISTRY: Optional[RegionRegistry] = None


def get_region_registry() -> RegionRegistry:
    global _REGISTRY
    if _REGISTRY is None:
        _REGISTRY = RegionRegistry()
    return _REGISTRY


def resolve_region_id(region_key: Optional[str] = None) -> str:
    return get_region_registry().resolve_id(region_key)


def get_region_profile(region_key: Optional[str] = None) -> RegionProfile:
    return get_region_registry().get(region_key)


def list_available_regions() -> List[Dict[str, Any]]:
    return [p.to_summary_dict() for p in get_region_registry().list_regions()]
