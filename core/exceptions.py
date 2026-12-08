"""Define custom exception handling and application-specific API errors."""

import logging

from django.http import JsonResponse
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import DatabaseError
from rest_framework import status
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.views import exception_handler
from core.responses import error_response

logger = logging.getLogger(__name__)



def not_found(request, exception=None):
    return JsonResponse(
        {"success": False, "message": "Not found", "data": None, "errors": None},
        status=404,
    )

def custom_exception_handler(exc, context):
    """Convert Django and DRF exceptions into a consistent API response."""
    if isinstance(exc, DjangoValidationError):
        exc = ValidationError(
            exc.message_dict if hasattr(exc, "error_dict") else exc.messages
        )

    response = exception_handler(exc, context)

    if response is None:
        logger.exception(
            "Unhandled error in %s", context.get("view"), exc_info=exc
        )

        if isinstance(exc, DatabaseError):
            message = "A database error occurred."
        else:
            message = "Internal server error."

        return error_response(message, status_code=500)

    data = response.data

    if isinstance(data, dict) and set(data) == {"detail"}:
        return error_response(
            str(data["detail"]),
            status_code=response.status_code,
        )

    return error_response(
        "Validation failed",
        errors=data,
        status_code=response.status_code,
    )


class APIError(APIException):
    """Provide a base exception for application-specific API errors."""

    status_code = 400
    default_detail = "Request failed"

    def __init__(self, message=None, status_code=None):
        """Initialize the API error with an optional message and status code."""
        super().__init__(detail=message)

        if status_code:
            self.status_code = status_code

class TaskNotFound(APIException):
    """Raised when a task does not exist or is not visible to the user."""

    status_code = status.HTTP_404_NOT_FOUND
    default_detail = "Task not found."
    default_code = "task_not_found"