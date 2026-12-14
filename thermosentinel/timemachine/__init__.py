"""
ThermoSentinel Historical Time Machine Replay Package.
Strict as-of-date historical surveillance evaluation with zero hindsight leakage.
"""

from thermosentinel.timemachine.config import ReplayEventConfig, load_sources_config
from thermosentinel.timemachine.data_loader import (
    AsOfSnapshot,
    LeakageError,
    get_data_as_of,
    generate_reported_vintages,
)
from thermosentinel.timemachine.detector import TimeMachineDetector, DayReplayResult
from thermosentinel.timemachine.engine import TimeMachineEngine
from thermosentinel.timemachine.metrics import ReplayOperationalMetrics, compute_replay_metrics

__all__ = [
    "ReplayEventConfig",
    "load_sources_config",
    "AsOfSnapshot",
    "LeakageError",
    "get_data_as_of",
    "generate_reported_vintages",
    "TimeMachineDetector",
    "DayReplayResult",
    "TimeMachineEngine",
    "ReplayOperationalMetrics",
    "compute_replay_metrics",
]

