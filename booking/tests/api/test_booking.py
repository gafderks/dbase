from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils.html import escape
from django.utils.timezone import now

from booking.models import PartOfDay
from booking.tests.factories import BookingFactory, EventFactory
from users.tests.factories import RoleFactory, SuperUserFactory, UserFactory


class BookingFormTest(TestCase):
    """The form of a booking is loaded when the user edits the booking."""

    def setUp(self):
        self.event = EventFactory(
            booking_start=now() - timedelta(days=1),
            booking_end=now() + timedelta(days=1),
            privileged_booking_end=now() + timedelta(days=2),
        )
        self.booking = BookingFactory(
            game__event=self.event,
            game__day=self.event.event_start,
            game__part_of_day=PartOfDay.MORNING,
            amount="12",
        )
        self.url = reverse("booking:api:edit_booking", args=[self.booking.pk])

    def get_list_page(self, group="all"):
        return self.client.get(
            reverse("booking:event_list_group", args=[self.event.slug, group])
        )

    def test_get_returns_form_with_current_values(self):
        self.client.force_login(SuperUserFactory())
        html = self.client.get(self.url).json()["form_html"]
        self.assertIn(f'id="id_booking_amount_{self.booking.pk}"', html)
        self.assertIn('value="12"', html)
        self.assertIn(f'data-materialid="{self.booking.material.pk}"', html)
        self.assertIn(f'action="{self.url}"', html)

    def test_columns_are_kept_after_rejected_form(self):
        self.client.force_login(SuperUserFactory())
        url = self.url + "?include_game=True&include_group=True"
        action = f'action="{escape(url)}"'
        self.assertIn(action, self.client.get(url).json()["form_html"])

        response = self.client.post(url, {"amount": " "}).json()
        self.assertFalse(response["success"])
        self.assertIn(action, response["form_html"])

        data = {
            "game": self.booking.game.pk,
            "material": self.booking.material.pk,
            "amount": "3",
        }
        response = self.client.post(url, data).json()
        self.assertTrue(response["success"])
        self.assertIn("data-group-id", response["booking_html"])
        # The booking can be edited again
        self.assertIn(f'data-form-url="{escape(url)}"', response["booking_html"])

    def test_page_has_url_instead_of_form(self):
        self.client.force_login(SuperUserFactory())
        slug = self.booking.game.group.slug
        for page, query in [
            (self.get_list_page(), "?include_game=True&include_group=True"),
            (self.get_list_page(slug), "?include_game=True"),
            (
                self.client.get(
                    reverse("booking:event_games_group", args=[self.event.slug, slug])
                ),
                "",
            ),
        ]:
            with self.subTest(query=query):
                self.assertContains(
                    page, f'data-form-url="{escape(self.url + query)}"', count=1
                )
                self.assertNotContains(page, "booking-form-update")

    def test_no_url_without_permission_to_edit(self):
        role = RoleFactory(permissions=["view_others_groups_bookings"])
        self.client.force_login(UserFactory(groups=[role]))
        page = self.get_list_page()
        self.assertContains(page, f'data-id="{self.booking.pk}"')
        self.assertNotContains(page, "data-form-url")
        self.assertEqual(self.client.get(self.url).status_code, 403)
