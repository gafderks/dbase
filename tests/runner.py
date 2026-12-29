import shutil
import tempfile

from django.conf import settings
from django.test.runner import DiscoverRunner
from django.test.utils import override_settings


class TempMediaMixin:
    """
    Mixin to create MEDIA_ROOT in temp and tear down when complete.
    Source: https://www.caktusgroup.com/blog/2013/06/26/media-root-and-django-tests/
    """

    def setup_test_environment(self):
        "Create temp directory and update MEDIA_ROOT and default storage."
        super(TempMediaMixin, self).setup_test_environment()
        self._temp_media = tempfile.mkdtemp()
        self._temporary_settings = override_settings(
            MEDIA_ROOT=self._temp_media,
            # A shared cache would mix up the thumbnails of tests that run in parallel
            CACHES={
                "default": {
                    "BACKEND": "django.core.cache.backends.dummy.DummyCache",
                }
            },
            # Prevents reading all static files again for every test client
            WHITENOISE_AUTOREFRESH=True,
            STORAGES={
                **settings.STORAGES,
                "default": {
                    "BACKEND": "django.core.files.storage.FileSystemStorage",
                },
            },
        )
        self._temporary_settings.enable()
        print("Set up temporary media storage")

    def teardown_test_environment(self):
        "Delete temp storage."
        super(TempMediaMixin, self).teardown_test_environment()
        self._temporary_settings.disable()
        shutil.rmtree(self._temp_media, ignore_errors=True)
        print("Removed temporary media storage")


class CustomTestSuitRunner(TempMediaMixin, DiscoverRunner):
    pass
