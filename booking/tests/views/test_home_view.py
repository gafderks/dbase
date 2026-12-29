from datetime import timedelta
from unittest.mock import patch

from django.conf import settings
from django.test import TestCase
from django.urls import reverse
from django.utils.timezone import now

from booking.tests.factories import EventFactory, MaterialFactory
from tests.utils import english
from users.tests.factories import UserFactory


class HomeViewTest(TestCase):
    def test_redirects_to_login(self):
        event = EventFactory()
        response = self.client.get("/")
        self.assertRedirects(response, reverse(settings.LOGIN_URL) + "?next=/")

    def test_redirects_to_event(self):
        # There is only one event
        event = EventFactory()
        self.client.force_login(UserFactory())
        response = self.client.get("/")
        self.assertRedirects(response, event.get_absolute_url(), status_code=302)

    @english
    def test_error_if_there_is_no_event(self):
        # There is no event
        self.client.force_login(UserFactory())
        response = self.client.get("/")
        self.assertTemplateUsed(response, "theme/alert.html")
        self.assertEqual(response.context["message"], "There are no open events.")

    @english
    def test_error_if_there_are_only_hidden_events(self):
        hidden_event = EventFactory(visible=False)
        self.client.force_login(UserFactory())
        response = self.client.get("/")
        self.assertTemplateUsed(response, "theme/alert.html")
        self.assertEqual(response.context["message"], "There are no open events.")

    @patch("rules.permissions.ObjectPermissionBackend.has_perm")
    def test_only_hidden_events_with_perm(self, mock_has_perm):
        mock_has_perm.return_value = True

        event = EventFactory(visible=False)
        user = UserFactory()
        self.client.force_login(user)
        response = self.client.get("/")
        self.assertRedirects(response, event.get_absolute_url(), status_code=302)
        mock_has_perm.assert_any_call(user, "booking.view_event", event)

    def test_redirects_to_visible_event(self):
        EventFactory.create_batch(4, visible=False)
        visible_event = EventFactory(visible=True)
        self.client.force_login(UserFactory())
        response = self.client.get("/")
        self.assertRedirects(
            response, visible_event.get_absolute_url(), status_code=302
        )

    def test_redirects_to_latest_event(self):
        EventFactory.create_batch(4, event_end=now() + timedelta(days=24))
        latest_event = EventFactory(event_end=now() + timedelta(days=50))
        self.client.force_login(UserFactory())
        response = self.client.get("/")
        self.assertRedirects(response, latest_event.get_absolute_url(), status_code=302)

    def test_alert_page_has_navigation_and_search(self):
        material = MaterialFactory()
        self.client.force_login(UserFactory())
        response = self.client.get("/")
        self.assertTemplateUsed(response, "theme/alert.html")
        # The search bar needs the script and the version of the materials
        self.assertContains(response, "catalog/js/app.min")
        self.assertEqual(
            response.context["typeahead_thumbprint"],
            material.last_modified.isoformat(),
        )

    def test_alert_page_lists_other_events(self):
        event = EventFactory()
        hidden_event = EventFactory(visible=False)
        self.client.force_login(UserFactory())
        response = self.client.get(hidden_event.get_absolute_url())
        self.assertTemplateUsed(response, "theme/alert.html")
        self.assertContains(response, event.get_absolute_url())
        self.assertNotContains(response, hidden_event.name)
