"""Module 11: Appointment Booking Service (unique IDs, transitions, conflict checks)."""

from __future__ import annotations

import secrets
from datetime import datetime, timezone

VALID_STATUS_TRANSITIONS = {
    "Pending": {"Confirmed", "Rescheduled", "Cancelled"},
    "Confirmed": {"Rescheduled", "Completed", "Cancelled"},
    "Rescheduled": {"Confirmed", "Completed", "Cancelled"},
    "Completed": set(),
    "Cancelled": set(),
}


def generate_appointment_code() -> str:
    year = datetime.now(timezone.utc).year
    token = secrets.token_hex(3).upper()
    return f"MS-{year}-{token}"


def is_valid_transition(current_status: str, new_status: str) -> bool:
    if current_status == new_status:
        return True
    allowed = VALID_STATUS_TRANSITIONS.get(current_status, set())
    return new_status in allowed
