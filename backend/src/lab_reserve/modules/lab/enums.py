from enum import StrEnum


class LabStatus(StrEnum):
    AVAILABLE = "available"
    MAINTENANCE = "maintenance"
    DISABLED = "disabled"
