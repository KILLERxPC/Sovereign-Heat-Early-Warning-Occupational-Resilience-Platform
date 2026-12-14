"""
ThermoSentinel - Population & Workforce Health Early Warning System.
"""

import os

# Keep matplotlib writable in containerized / read-only home environments
os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl")
try:
    os.makedirs("/tmp/mpl", exist_ok=True)
except OSError:
    pass

__version__ = "0.2.0"
