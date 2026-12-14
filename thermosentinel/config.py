"""
Configuration and international regional profiles for ThermoSentinel.
"""

from pathlib import Path
from typing import Dict, Any, Optional

from thermosentinel.regions.registry import (
    DEFAULT_REGION_ID,
    get_region_registry,
    get_region_profile,
    resolve_region_id,
)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
BRONZE_DIR = DATA_DIR / "bronze"
SILVER_DIR = DATA_DIR / "silver"
GOLD_DIR = DATA_DIR / "gold"
CACHE_DIR = DATA_DIR / "cache"
MODELS_DIR = BASE_DIR / "thermosentinel" / "nlp" / "artifacts"
DETECTION_MODELS_DIR = BASE_DIR / "thermosentinel" / "detection" / "artifacts"

# Small cell suppression threshold (CMS guideline: k <= 10)
SMALL_CELL_K = 10

# Workplace minimum group size (views require >= 50 workers, rates only)
WORKPLACE_MIN_GROUP_SIZE = 50

# Spatial H3 Resolutions
H3_RES_DETECTION = 7  # ~5.16 km2 area
H3_RES_COARSE = 6     # ~36.1 km2 area

# Default Differential Privacy Epsilon (budget per aggregate release)
DEFAULT_DP_EPSILON = 1.0

# WBGT heat stress thresholds (°C)
WBGT_CAUTION = 28.0
WBGT_EXTREME_CAUTION = 30.0
WBGT_DANGER = 32.0

# Supported signal types
SIGNAL_TYPES = [
    "weather_wbgt",
    "air_quality",
    "clinical_syndromic",
    "lab_positivity",
    "workplace_absence",
    "workplace_incident",
]

# --- Sentinel On-Site Hardware Node Configuration ---
SENTINEL_SIGNAL_TYPES = [
    "wbgt_onsite",
    "air_temp_onsite",
    "rh_onsite",
    "globe_temp_onsite",
]

SENTINEL_UPLOAD_INTERVAL_SECS = 60
SENTINEL_OFFLINE_THRESHOLD_SECS = 180
SENTINEL_VALID_UNTIL_BUFFER_SECS = 360
SENTINEL_MAX_NODES_PER_SITE = 5

SENTINEL_BOUNDS = {
    "air_temp_c":   (-10.0, 65.0),
    "rh_pct":       (0.0, 100.0),
    "globe_temp_c": (-10.0, 85.0),
    "wbgt_est_c":   (-5.0, 50.0),
}

SENTINEL_LOCATION_EXACT_THRESHOLD_M = 50.0
SENTINEL_LOCATION_INFERRED_THRESHOLD_M = 1000.0

# Dynamically loaded international region profiles (plus legacy aliases "uae" & "tamilnadu")
REGIONAL_PROFILES: Dict[str, Dict[str, Any]] = get_region_registry().as_legacy_profiles()


def get_region_config(region_key: Optional[str] = None) -> Dict[str, Any]:
    """Retrieve legacy-compatible configuration dict for the selected region."""
    profile = get_region_profile(region_key or DEFAULT_REGION_ID)
    return profile.to_legacy_dict()


__all__ = [
    "BASE_DIR",
    "DATA_DIR",
    "BRONZE_DIR",
    "SILVER_DIR",
    "GOLD_DIR",
    "CACHE_DIR",
    "MODELS_DIR",
    "DETECTION_MODELS_DIR",
    "SMALL_CELL_K",
    "WORKPLACE_MIN_GROUP_SIZE",
    "H3_RES_DETECTION",
    "H3_RES_COARSE",
    "DEFAULT_DP_EPSILON",
    "WBGT_CAUTION",
    "WBGT_EXTREME_CAUTION",
    "WBGT_DANGER",
    "SIGNAL_TYPES",
    "SENTINEL_SIGNAL_TYPES",
    "SENTINEL_UPLOAD_INTERVAL_SECS",
    "SENTINEL_OFFLINE_THRESHOLD_SECS",
    "SENTINEL_VALID_UNTIL_BUFFER_SECS",
    "SENTINEL_MAX_NODES_PER_SITE",
    "SENTINEL_BOUNDS",
    "SENTINEL_LOCATION_EXACT_THRESHOLD_M",
    "SENTINEL_LOCATION_INFERRED_THRESHOLD_M",
    "REGIONAL_PROFILES",
    "DEFAULT_REGION_ID",
    "get_region_config",
    "get_region_profile",
    "get_region_registry",
    "resolve_region_id",
]
