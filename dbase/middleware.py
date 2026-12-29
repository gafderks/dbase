from django.http import HttpResponse


class HealthCheckMiddleware:
    """
    Answers health checks of the platform that runs the application. It needs to be the
    first middleware, as health checks may use any hostname and do not use HTTPS.
    """

    PATH = "/healthz"

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path == self.PATH:
            return HttpResponse("OK", content_type="text/plain")
        return self.get_response(request)
