"""
ThermoSentinel Impact Modeling System
=============================
Translates early detection performance into quantifiable health and economic impact.
All projections are mathematically derived from validated detection parameters,
explicit workforce assumptions, and credible public health baselines.
"""

from thermosentinel.impact.models import (
    WorkforceAssumptions,
    EconomicAssumptions,
    ClinicalAssumptions,
    DetectionPerformanceParams,
    ImpactEstimate,
    ScenarioBounds,
    SensitivityMatrix,
    DistrictPolicyEvidence,
    PolicyReportSummary,
)
from thermosentinel.impact.calculator import HealthResilienceImpactCalculator
from thermosentinel.impact.policy_report import DistrictPolicyEvidenceGenerator

__all__ = [
    "WorkforceAssumptions",
    "EconomicAssumptions",
    "ClinicalAssumptions",
    "DetectionPerformanceParams",
    "ImpactEstimate",
    "ScenarioBounds",
    "SensitivityMatrix",
    "DistrictPolicyEvidence",
    "PolicyReportSummary",
    "HealthResilienceImpactCalculator",
    "DistrictPolicyEvidenceGenerator",
]

