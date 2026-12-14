"""
ThermoSentinel REST API and Frontend package.
"""

from thermosentinel.api.app import app
from thermosentinel.api.rbac import EntraRole, AuthenticatedUser

__all__ = ["app", "EntraRole", "AuthenticatedUser"]

