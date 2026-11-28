"""Domain errors translated to safe API responses by the route layer."""
from __future__ import annotations


class MediFlowError(Exception):
    status_code = 400
    code = "bad_request"

    def __init__(self, message: str, details: dict | None = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}


class NotFoundError(MediFlowError):
    status_code = 404
    code = "not_found"


class SlotUnavailableError(MediFlowError):
    status_code = 409
    code = "slot_unavailable"


class AppointmentConflictError(MediFlowError):
    status_code = 409
    code = "appointment_conflict"


class ValidationError(MediFlowError):
    status_code = 422
    code = "validation_error"
