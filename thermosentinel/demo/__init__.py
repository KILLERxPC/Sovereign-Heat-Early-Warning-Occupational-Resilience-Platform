"""
ThermoSentinel Interactive Mock & Offline Demo Mode Package.

Provides deterministic multi-region synthetic alerts, virtual Sentinel IoT
node escalation playback, guided scenario story beats, and one-click demo state
resetting gated by `THERMOSENTINEL_DEMO_MODE`.
"""

from thermosentinel.demo.scenarios import (
    DEMO_STORY_BEATS,
    get_demo_scenarios,
    is_demo_mode,
)
from thermosentinel.demo.seeder import (
    DemoStateManager,
    get_demo_manager,
)

__all__ = [
    "DEMO_STORY_BEATS",
    "DemoStateManager",
    "get_demo_manager",
    "get_demo_scenarios",
    "is_demo_mode",
]
