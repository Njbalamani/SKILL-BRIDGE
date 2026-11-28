"""Consistent API error responses."""

from rest_framework.exceptions import ValidationError
from rest_framework.views import exception_handler


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return None
    errors = response.data
    if isinstance(errors, ValidationError):
        errors = errors.detail
    message = "Request could not be completed."
    if isinstance(errors, dict) and "detail" in errors:
        message = str(errors["detail"])
        errors = {}
    response.data = {"success": False, "message": message, "errors": errors, "status_code": response.status_code}
    return response
