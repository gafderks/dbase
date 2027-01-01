from django.http import HttpResponse
from django.middleware.gzip import GZipMiddleware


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


class CompressionMiddleware(GZipMiddleware):
    """
    Compresses pages and API responses. Uploaded files are streamed and are left alone,
    as most of them are images that are compressed already.
    """

    def process_response(self, request, response):
        if response.streaming:
            return response
        return super().process_response(request, response)
