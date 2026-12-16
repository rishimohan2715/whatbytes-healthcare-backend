from rest_framework.views import exception_handler


def custom_exception_handler(exc, context):
    """Wraps DRF's default error responses in a consistent
    {"error": {"detail": ..., "status_code": ...}} shape, so API
    consumers don't have to branch on whether a field error, an auth
    error, or a 404 came back in a different format.
    """
    response = exception_handler(exc, context)

    if response is not None:
        response.data = {
            "error": {
                "detail": response.data,
                "status_code": response.status_code,
            }
        }

    return response
