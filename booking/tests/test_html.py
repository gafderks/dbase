from io import StringIO

from django.core.management import call_command
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from booking.html import sanitize_html
from booking.tests.factories import MaterialFactory
from users.tests.factories import SuperUserFactory, UserFactory

UNSAFE = '<p onclick="alert(1)">Tent<script>alert(1)</script></p>'


class SanitizeHtmlTest(SimpleTestCase):
    def test_keeps_editor_html(self):
        for html in [
            "<p><strong>Tent</strong> <em>for</em> <u>four</u></p>",
            "<ul><li>One</li></ul><hr><ol><li>Two</li></ol>",
            '<img alt="Tent" src="https://example.com/a.jpg" style="float:left;width:200px">',
            '<img src="/media/materials/a.jpg" width="200" height="100">',
            '<img src="data:image/png;base64,iVBORw0KGgo=">',
            '<iframe src="https://www.youtube.com/embed/abc" allowfullscreen="" '
            'referrerpolicy="strict-origin-when-cross-origin"></iframe>',
        ]:
            with self.subTest(html=html):
                self.assertHTMLEqual(sanitize_html(html), html)

    def test_removes_harmful_html(self):
        for html in [
            UNSAFE,
            '<img src="x" onerror="alert(1)">',
            '<img src="data:image/svg+xml;base64,alert">',
            '<a href="javascript:alert(1)">x</a>',
            '<a href="data:text/html;base64,alert">x</a>',
            '<a href=" da\nta:text/html,alert">x</a>',
            '<iframe src="https://example.com/alert"></iframe>',
            '<iframe src="https://www.youtube.com.example.com/embed/alert"></iframe>',
            '<iframe srcdoc="alert"></iframe>',
            '<p style="position:fixed;top:0">Tent</p>',
        ]:
            with self.subTest(html=html):
                result = sanitize_html(html)
                self.assertNotIn("alert", result)
                self.assertNotIn("position", result)


class DescriptionTest(TestCase):
    def setUp(self):
        self.material = MaterialFactory(description=UNSAFE)

    def test_catalog_shows_safe_description(self):
        self.client.force_login(UserFactory())
        response = self.client.get(self.material.get_absolute_url())
        self.assertContains(response, "<p>Tent</p>")
        self.assertNotContains(response, "alert(1)")

    def test_export_contains_safe_description(self):
        self.client.force_login(UserFactory())
        response = self.client.get("/booking/api/material?format=woocommerce")
        self.assertContains(response, "<p>Tent</p>")
        self.assertNotContains(response, "alert(1)")

    def test_admin_uses_rich_text_editor(self):
        self.client.force_login(SuperUserFactory())
        response = self.client.get(
            reverse("admin:booking_material_change", args=[self.material.pk])
        )
        self.assertContains(response, "rich-text-editor")
        self.assertContains(response, "dbase/js/editor.min")

    def test_checkdescriptions_reports_without_changing(self):
        MaterialFactory(description="<p>Fine</p>")
        out = StringIO()
        call_command("checkdescriptions", stdout=out)
        self.assertIn("2 descriptions checked, 1 contain", out.getvalue())
        self.assertIn("<script>", out.getvalue())
        self.material.refresh_from_db()
        self.assertEqual(self.material.description, UNSAFE)
