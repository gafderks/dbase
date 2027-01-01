from functools import wraps

from django.conf import settings
from django.http import JsonResponse
from django.utils.crypto import constant_time_compare


def _has_valid_token(request):
    if not settings.MATERIAL_API_TOKEN:
        return False
    scheme, _, header_token = request.headers.get("Authorization", "").partition(" ")
    if scheme.lower() != "bearer":
        header_token = ""
    token = header_token.strip() or request.GET.get("token", "")
    return constant_time_compare(token, settings.MATERIAL_API_TOKEN)


def login_or_token_required(view):
    """
    Allows logged in users, and external systems that supply MATERIAL_API_TOKEN as
    "Authorization: Bearer <token>" header or as "token" query parameter.
    """

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if request.user.is_authenticated or _has_valid_token(request):
            return view(request, *args, **kwargs)
        return JsonResponse({"error": "Authentication required"}, status=403)

    return wrapper
