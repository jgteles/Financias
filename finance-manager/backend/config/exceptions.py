from rest_framework.views import exception_handler
from rest_framework.response import Response


def standard_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return response

    data = response.data
    if isinstance(data, dict):
        detail = data.get("detail")
        if not detail:
            detail = "Dados inválidos."
        if isinstance(detail, (list, tuple)):
            detail = str(detail[0])
        errors = data
    else:
        detail = str(data)
        errors = {"detail": data}

    return Response({"error": {"code": response.status_code, "message": str(detail), "details": errors}}, status=response.status_code)
