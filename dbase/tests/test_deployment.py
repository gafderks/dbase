import gzip
from pathlib import Path

from django.conf import settings
from django.contrib.staticfiles.storage import staticfiles_storage
from django.test import SimpleTestCase, TestCase, override_settings


class HealthCheckTest(SimpleTestCase):
    """Health checks may use any hostname, do not use HTTPS and expect a 200."""

    @override_settings(SECURE_SSL_REDIRECT=True, ALLOWED_HOSTS=["example.com"])
    def test_health_check(self):
        response = self.client.get("/healthz", headers={"host": "platform.internal"})
        self.assertEqual(response.status_code, 200)

    @override_settings(ALLOWED_HOSTS=["example.com"])
    def test_other_pages_check_hostname(self):
        response = self.client.get(
            "/users/login/", headers={"host": "platform.internal"}
        )
        self.assertEqual(response.status_code, 400)


@override_settings(SECURE_SSL_REDIRECT=True)
class ProxyTest(TestCase):
    def test_redirects_to_https(self):
        response = self.client.get("/users/login/")
        self.assertRedirects(
            response,
            "https://testserver/users/login/",
            301,
            fetch_redirect_response=False,
        )

    @override_settings(SECURE_PROXY_SSL_HEADER=("HTTP_X_FORWARDED_PROTO", "https"))
    def test_no_redirect_behind_https_proxy(self):
        response = self.client.get(
            "/users/login/", headers={"X-Forwarded-Proto": "https"}
        )
        self.assertEqual(response.status_code, 200)


class FilesTest(SimpleTestCase):
    def setUp(self):
        self.file = Path(settings.MEDIA_ROOT) / "file with space.txt"
        self.file.write_text("uploaded")
        self.addCleanup(self.file.unlink)
        self.url = "/media/file%20with%20space.txt"

    @override_settings(SERVE_MEDIA=True)
    def test_serves_media(self):
        response = self.client.get(self.url)
        self.assertEqual(response.getvalue(), b"uploaded")
        self.assertIn("max-age", response["Cache-Control"])

    @override_settings(SERVE_MEDIA=True)
    def test_does_not_serve_other_files(self):
        for path in ["../manage.py", "%2e%2e/manage.py", "/etc/passwd", ""]:
            with self.subTest(path=path):
                response = self.client.get("/media/" + path)
                self.assertIn(response.status_code, [400, 404])

    @override_settings(SERVE_MEDIA=False, DEBUG=False)
    def test_media_is_optional(self):
        self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_serves_static_files_forever(self):
        response = self.client.get(staticfiles_storage.url("dbase/js/app.min.js"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("immutable", response["Cache-Control"])


class TestIsolationTest(SimpleTestCase):
    def test_uploaded_files_are_not_used(self):
        self.assertNotIn(settings.BASE_DIR, Path(settings.MEDIA_ROOT).parents)


class CompressionTest(TestCase):
    GZIP = {"Accept-Encoding": "gzip, deflate, br"}

    def test_compresses_pages(self):
        response = self.client.get("/users/login/", headers=self.GZIP)
        self.assertEqual(response["Content-Encoding"], "gzip")
        self.assertIn("Accept-Encoding", response["Vary"])
        self.assertIn(b"</html>", gzip.decompress(response.content))

    def test_does_not_compress_without_browser_support(self):
        response = self.client.get("/users/login/")
        self.assertNotIn("Content-Encoding", response)
        self.assertIn(b"</html>", response.content)

    @override_settings(SERVE_MEDIA=True)
    def test_does_not_compress_uploaded_files(self):
        file = Path(settings.MEDIA_ROOT) / "large.jpg"
        file.write_bytes(b"image" * 1000)
        self.addCleanup(file.unlink)
        response = self.client.get("/media/large.jpg", headers=self.GZIP)
        self.assertNotIn("Content-Encoding", response)
        self.assertEqual(response["Content-Length"], "5000")
        self.assertEqual(len(response.getvalue()), 5000)
