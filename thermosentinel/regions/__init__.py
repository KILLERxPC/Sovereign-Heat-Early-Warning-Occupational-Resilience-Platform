"""
International Region & Jurisdiction Registry for ThermoSentinel.
"""

from .registry import (
    RegionProfile,
    MapBounds,
    CurrencyConfig,
    RegionEconomicDefaults,
    ClimateBaseline,
    JurisdictionRules,
    DistrictConfig,
    SiteConfig,
    DepotConfig,
    ClinicHubConfig,
    OpenAQStationConfig,
    RegionRegistry,
    get_region_registry,
    get_region_profile,
    list_available_regions,
    resolve_region_id,
    DEFAULT_REGION_ID,
)

__all__ = [
    "RegionProfile",
    "MapBounds",
    "CurrencyConfig",
    "RegionEconomicDefaults",
    "ClimateBaseline",
    "JurisdictionRules",
    "DistrictConfig",
    "SiteConfig",
    "DepotConfig",
    "ClinicHubConfig",
    "OpenAQStationConfig",
    "RegionRegistry",
    "get_region_registry",
    "get_region_profile",
    "list_available_regions",
    "resolve_region_id",
    "DEFAULT_REGION_ID",
]
