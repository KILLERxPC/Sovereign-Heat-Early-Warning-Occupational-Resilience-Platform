"""
International 'Exposure-to-Seeking' Spatio-Temporal Deconvolution Engine.
Back-projects delayed residential/community clinic visits onto upstream industrial
or outdoor exposure worksites across any configured RegionProfile.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import h3

from thermosentinel.config import H3_RES_DETECTION
from thermosentinel.regions.registry import RegionProfile, get_region_profile, get_region_registry


@dataclass(frozen=True)
class SpatialLocation:
    """Geographic point with identifier and district metadata."""
    location_id: str
    name: str
    latitude: float
    longitude: float
    district: str
    h3_res7: str
    location_type: str  # "industrial_worksite", "residential_camp", "clinical_facility"


@dataclass
class ClinicalSeekingCluster:
    """Observed cluster of clinical presentations at a healthcare facility."""
    clinic_id: str
    clinic_name: str
    district: str
    latitude: float
    longitude: float
    seeking_timestamp: str  # ISO format
    case_count: int
    primary_symptom: str = "heat_exhaustion"


@dataclass
class DeconvolvedSourceCandidate:
    """Candidate upstream exposure site with attributed posterior probability."""
    site_id: str
    site_name: str
    district: str
    latitude: float
    longitude: float
    posterior_probability: float  # 0.0 to 1.0
    attributed_cases: float
    mean_exposure_wbgt: float
    estimated_exposure_window_utc: str
    transit_flow_weight: float
    incubation_lag_hours: float


@dataclass
class SpatialUncertaintyEllipse:
    """Geometric parameters for rendering spatial uncertainty bounds on maps."""
    center_latitude: float
    center_longitude: float
    semi_major_axis_km: float
    semi_minor_axis_km: float
    angle_degrees: float
    confidence_level: float = 0.95


@dataclass
class DeconvolutionResult:
    """Comprehensive result of spatio-temporal back-projection."""
    seeking_cluster: ClinicalSeekingCluster
    candidates: List[DeconvolvedSourceCandidate]
    primary_source_site_id: str
    spatial_resolution: str
    confidence_ellipse: SpatialUncertaintyEllipse
    explanation: str


def build_region_candidate_sites(region: RegionProfile) -> Dict[str, SpatialLocation]:
    """Constructs occupational candidate SpatialLocation objects from a RegionProfile."""
    dist_names = {d.id: d.name for d in region.districts}
    excluded_types = {"hospital", "clinic", "indoor_office", "indoor_food_processing"}
    out: Dict[str, SpatialLocation] = {}
    for s in region.sites:
        if s.site_type in excluded_types:
            continue
        h3_idx = h3.latlng_to_cell(s.lat, s.lon, H3_RES_DETECTION)
        d_name = dist_names.get(s.district_id, s.district_id)
        out[s.id] = SpatialLocation(
            location_id=s.id,
            name=s.name,
            latitude=s.lat,
            longitude=s.lon,
            district=d_name,
            h3_res7=h3_idx,
            location_type=s.site_type,
        )
    if not out and region.sites:
        # Fallback if all configured sites are non-standard types
        for s in region.sites:
            h3_idx = h3.latlng_to_cell(s.lat, s.lon, H3_RES_DETECTION)
            out[s.id] = SpatialLocation(
                location_id=s.id,
                name=s.name,
                latitude=s.lat,
                longitude=s.lon,
                district=dist_names.get(s.district_id, s.district_id),
                h3_res7=h3_idx,
                location_type=s.site_type,
            )
    return out


# Legacy reference aliases built from ae_dubai profile for compatibility
_AE_PROFILE = get_region_profile("ae_dubai")
DUBAI_INDUSTRIAL_SITES: Dict[str, SpatialLocation] = build_region_candidate_sites(_AE_PROFILE)
TRANSIT_CONNECTIVITY_MATRIX: Dict[str, Dict[str, float]] = dict(_AE_PROFILE.transit_matrix)


def weibull_incubation_density(lag_hours: float, shape: float = 3.0, scale: float = 7.0) -> float:
    """
    Probability density of incubation lag between occupational exposure and
    healthcare seeking using a 2-parameter Weibull distribution.
    """
    if lag_hours <= 0:
        return 0.0
    x_over_scale = lag_hours / scale
    return (shape / scale) * (x_over_scale ** (shape - 1.0)) * math.exp(-(x_over_scale ** shape))


def compute_haversine_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Computes great-circle distance between two GPS coordinates in kilometers."""
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    return r * 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


def _resolve_transit_weight(
    site_id: str,
    site: SpatialLocation,
    cluster: ClinicalSeekingCluster,
    transit_matrix: Dict[str, Dict[str, float]],
    dist_km: float,
) -> float:
    """Looks up empirical transit weight or falls back to small prior / gravity model."""
    priors = transit_matrix.get(site_id, {})
    if priors:
        if cluster.district in priors:
            return float(priors[cluster.district])
        q = cluster.district.lower()
        for k, v in priors.items():
            if q in k.lower() or k.lower() in q:
                return float(v)
        return 0.05
    if transit_matrix:
        return 0.05
    # Gravity-decay prior for regions without an explicit commuter transit matrix
    return max(0.05, round(0.45 * math.exp(-dist_km / 20.0), 3))


def deconvolve_seeking_cluster(
    cluster: ClinicalSeekingCluster,
    site_wbgt_series: Dict[str, float],
    candidate_sites: Optional[Dict[str, SpatialLocation]] = None,
    mean_lag_hours: float = 6.0,
    region_key: Optional[str] = None,
    transit_matrix: Optional[Dict[str, Dict[str, float]]] = None,
) -> DeconvolutionResult:
    """
    Deconvolves a clinical seeking cluster at any regional clinic into likely upstream
    exposure sites using transit priors, Weibull lag likelihood, and WBGT intensity.
    """
    registry = get_region_registry()
    region: Optional[RegionProfile] = None
    if region_key:
        region = registry.get(region_key)
    else:
        for sid in site_wbgt_series.keys():
            region = registry.find_region_for_site(sid)
            if region is not None:
                break
        if region is None:
            for prof in registry.list_regions():
                if any(
                    cluster.district.lower() in h.district_name.lower()
                    or h.district_name.lower() in cluster.district.lower()
                    for h in prof.clinic_hubs
                ):
                    region = prof
                    break
        if region is None:
            region = registry.get()

    if candidate_sites is None:
        candidate_sites = build_region_candidate_sites(region)
    if transit_matrix is None:
        transit_matrix = region.transit_matrix or {}

    unnormalized_scores: Dict[str, float] = {}
    candidate_details: Dict[str, Dict[str, Any]] = {}

    lag_likelihood = weibull_incubation_density(mean_lag_hours)

    for site_id, site in candidate_sites.items():
        dist_km = compute_haversine_distance_km(
            site.latitude, site.longitude, cluster.latitude, cluster.longitude
        )
        transit_weight = _resolve_transit_weight(site_id, site, cluster, transit_matrix, dist_km)
        mean_wbgt = float(site_wbgt_series.get(site_id, 30.0))
        thermal_hazard = math.exp(max(0.0, mean_wbgt - 30.0) * 0.4)
        spatial_friction = math.exp(-dist_km / 35.0)

        score = transit_weight * lag_likelihood * thermal_hazard * spatial_friction
        unnormalized_scores[site_id] = score
        candidate_details[site_id] = {
            "site": site,
            "mean_wbgt": mean_wbgt,
            "transit_weight": transit_weight,
            "distance_km": dist_km,
        }

    total_score = sum(unnormalized_scores.values()) or 1.0

    seeking_dt = datetime.fromisoformat(cluster.seeking_timestamp.replace("Z", "+00:00"))
    exp_start = (seeking_dt - timedelta(hours=mean_lag_hours + 2.0)).strftime("%H:%M")
    exp_end = (seeking_dt - timedelta(hours=mean_lag_hours - 2.0)).strftime("%H:%M UTC")
    exp_window_str = f"{exp_start} - {exp_end}"

    candidates_list: List[DeconvolvedSourceCandidate] = []
    for site_id, score in unnormalized_scores.items():
        post_p = score / total_score
        details = candidate_details[site_id]
        site = details["site"]
        candidates_list.append(
            DeconvolvedSourceCandidate(
                site_id=site_id,
                site_name=site.name,
                district=site.district,
                latitude=site.latitude,
                longitude=site.longitude,
                posterior_probability=round(post_p, 3),
                attributed_cases=round(cluster.case_count * post_p, 1),
                mean_exposure_wbgt=round(details["mean_wbgt"], 1),
                estimated_exposure_window_utc=exp_window_str,
                transit_flow_weight=round(details["transit_weight"], 2),
                incubation_lag_hours=mean_lag_hours,
            )
        )

    candidates_list.sort(key=lambda c: c.posterior_probability, reverse=True)
    primary = candidates_list[0] if candidates_list else None
    primary_id = primary.site_id if primary else "UNKNOWN"

    weighted_lat = sum(c.latitude * c.posterior_probability for c in candidates_list)
    weighted_lon = sum(c.longitude * c.posterior_probability for c in candidates_list)
    variance_lat = sum(c.posterior_probability * (c.latitude - weighted_lat) ** 2 for c in candidates_list)
    variance_lon = sum(c.posterior_probability * (c.longitude - weighted_lon) ** 2 for c in candidates_list)

    semi_major = max(2.5, math.sqrt(variance_lat) * 111.0 * 2.0)
    semi_minor = max(1.5, math.sqrt(variance_lon) * max(30.0, 111.0 * math.cos(math.radians(weighted_lat))) * 2.0)

    ellipse = SpatialUncertaintyEllipse(
        center_latitude=round(weighted_lat, 4),
        center_longitude=round(weighted_lon, 4),
        semi_major_axis_km=round(semi_major, 2),
        semi_minor_axis_km=round(semi_minor, 2),
        angle_degrees=35.0,
        confidence_level=0.95,
    )

    if primary is not None:
        explanation = (
            f"Deconvolved {cluster.case_count} presentations at {cluster.clinic_name} ({cluster.district}). "
            f"Upstream Bayesian back-projection identifies {primary.site_name} ({primary.district}) as the primary "
            f"exposure origin (Posterior Probability: {primary.posterior_probability * 100:.1f}%) with estimated "
            f"exposure {mean_lag_hours:.1f} hours prior during peak WBGT {primary.mean_exposure_wbgt}°C."
        )
    else:
        explanation = f"No candidate upstream worksites configured for {cluster.district}."

    return DeconvolutionResult(
        seeking_cluster=cluster,
        candidates=candidates_list,
        primary_source_site_id=primary_id,
        spatial_resolution="H3 Resolution 7 (~5.16 km²)",
        confidence_ellipse=ellipse,
        explanation=explanation,
    )
