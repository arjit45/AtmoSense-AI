"""Role-Based Access Control definitions."""
from enum import Enum


class Role(str, Enum):
    DEVICE = "DEVICE"
    VIEWER = "VIEWER"
    ANALYST = "ANALYST"
    ADMIN = "ADMIN"
