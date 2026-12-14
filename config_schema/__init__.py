"""Declarative validation for device settings.

A ``Schema`` lists the settings a device accepts, their types, ranges and
defaults. ``validate`` returns the settings that are safe to use plus every
problem it found, so a device can refuse a bad configuration and say why in one
pass instead of failing on the first field.
"""

from .schema import Error, Field, Report, Schema

__all__ = ["Schema", "Field", "Report", "Error"]

__version__ = "0.1.0"
