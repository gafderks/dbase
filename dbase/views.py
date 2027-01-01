from django.conf import settings
from django.http import Http404
from django.views.decorators.cache import cache_control
from django.views.static import serve


@cache_control(public=True, max_age=24 * 60 * 60)
def media(request, path):
    """
    Serves uploaded files. Only used if there is no separate web server for these files.
    """
    if not (settings.SERVE_MEDIA or settings.DEBUG):
        raise Http404()
    return serve(request, path, document_root=settings.MEDIA_ROOT)
