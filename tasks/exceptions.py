from django.http import JsonResponse

def not_found(request, exception=None):
    return JsonResponse(
        {"success": False, "message": "Not found", "data": None, "errors": None},
        status=404,
    )