"""Tests for bugs that were found and fixed."""

import base64
import csv
import io
import re
from datetime import timedelta

from crispy_forms.utils import render_crispy_form
from django.test import TestCase
from django.urls import reverse
from django.utils.timezone import now
from openpyxl import load_workbook

from booking.forms import BookingForm, GameForm
from booking.models import Booking, Event, Game, PartOfDay
from booking.models.list_view_filter import ListView
from booking.tests.factories import BookingFactory, EventFactory, GameFactory
from booking.tests.factories import MaterialAliasFactory, MaterialFactory
from booking.tests.factories.list_view_filter import ListViewFilterFactory
from tests.utils import english
from users.models import Group
from users.models.user import get_sentinel_user
from users.tests.factories import GroupFactory, RoleFactory
from users.tests.factories import SuperUserFactory, UserFactory


class ForeignGroupTest(TestCase):
    """Users may not touch games and bookings of other groups."""

    def setUp(self):
        event = EventFactory(
            booking_start=now() - timedelta(days=1),
            booking_end=now() + timedelta(days=1),
            privileged_booking_end=now() + timedelta(days=2),
        )
        self.user = UserFactory()
        self.own_game = GameFactory(creator=self.user, event=event)
        self.other_game = GameFactory(event=event)
        self.other_booking = BookingFactory(
            game=self.other_game, requester=self.other_game.creator
        )
        self.client.force_login(self.user)

    def test_cannot_move_booking_of_other_group_to_own_game(self):
        response = self.client.post(
            reverse("booking:api:edit_booking", args=[self.other_booking.pk]),
            {
                "game": self.own_game.pk,
                "material": self.other_booking.material.pk,
                "amount": "1",
            },
        )
        self.assertEqual(response.status_code, 403)
        self.other_booking.refresh_from_db()
        self.assertEqual(self.other_booking.game, self.other_game)

    def test_cannot_move_game_of_other_group_to_own_group(self):
        response = self.client.post(
            reverse("booking:api:edit_game", args=[self.other_game.pk]),
            {
                "name": "Mine",
                "day": self.other_game.day.isoformat(),
                "part_of_day": PartOfDay.MORNING,
                "group": self.user.group.pk,
                "event": self.other_game.event.pk,
            },
        )
        self.assertEqual(response.status_code, 403)
        self.other_game.refresh_from_db()
        self.assertNotEqual(self.other_game.group, self.user.group)

    def test_cannot_open_booking_or_game_of_other_group(self):
        for url in [
            reverse("booking:api:edit_booking", args=[self.other_booking.pk]),
            reverse("booking:api:edit_game", args=[self.other_game.pk]),
        ]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 403)

    def test_can_still_edit_own_booking(self):
        booking = BookingFactory(game=self.own_game, requester=self.user)
        response = self.client.post(
            reverse("booking:api:edit_booking", args=[booking.pk]),
            {
                "game": self.own_game.pk,
                "material": booking.material.pk,
                "amount": "7",
            },
        )
        self.assertTrue(response.json()["success"])
        booking.refresh_from_db()
        self.assertEqual(booking.amount, "7")


class RequestTest(TestCase):
    def setUp(self):
        self.client.force_login(SuperUserFactory())

    def test_changes_require_post(self):
        booking = BookingFactory()
        for url in [
            reverse("booking:api:delete_booking", args=[booking.pk]),
            reverse("booking:api:move_game", args=[booking.game.pk, "up"]),
            reverse("booking:api:delete_game", args=[booking.game.pk]),
        ]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 405)
        self.assertTrue(Booking.objects.filter(pk=booking.pk).exists())
        self.assertTrue(Game.objects.filter(pk=booking.game.pk).exists())

    def test_incomplete_game_is_refused(self):
        response = self.client.post(reverse("booking:api:new_game"), {"name": "Game"})
        self.assertFalse(response.json()["success"])

    def test_woocommerce_export_without_materials(self):
        response = self.client.get("/booking/api/material?format=woocommerce")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.content.startswith(b"sku,"))

    def test_woocommerce_export_escapes_text(self):
        material = MaterialFactory()
        MaterialAliasFactory(material=material, name="Rope <b>& tape")
        response = self.client.get("/booking/api/material?format=woocommerce")
        rows = list(csv.DictReader(io.StringIO(response.content.decode())))
        self.assertIn("Rope &lt;b&gt;&amp; tape", rows[0]["post_content"])

    def test_camera_upload_adds_image(self):
        material = MaterialFactory(images=[])
        image = base64.b64encode(b"image").decode()
        response = self.client.post(
            reverse("camera:update_image"),
            {"material": material.pk, "image": f"data:image/png;base64,{image}"},
        )
        self.assertEqual(response.json(), {"status": "success"})
        self.assertEqual(material.images.count(), 1)


class RejectedFormTest(TestCase):
    """A page has several of these forms, so rejected forms need their own ids."""

    def get_ids(self, url_name, data):
        response = self.client.post(reverse(url_name), data).json()
        self.assertFalse(response["success"])
        ids = re.findall(r' id="([^"]+)"', response["form_html"])
        self.assertTrue(ids)
        return set(ids)

    def test_ids_are_unique(self):
        self.client.force_login(SuperUserFactory())
        for url_name in ["booking:api:new_game", "booking:api:new_booking"]:
            with self.subTest(url_name=url_name):
                first = self.get_ids(url_name, {"comment": "x", "name": " "})
                second = self.get_ids(url_name, {"comment": "x", "name": " "})
                self.assertEqual(first & second, set())


class FormStyleTest(TestCase):
    """Without these classes the fields overlap each other."""

    def test_fields_have_bootstrap_classes(self):
        booking_html = render_crispy_form(BookingForm())
        game_html = render_crispy_form(GameForm())
        for html, name, css_class in [
            (booking_html, "amount", "form-control"),
            (booking_html, "comment", "form-control"),
            (game_html, "name", "form-control"),
            (game_html, "part_of_day", "form-select"),
        ]:
            with self.subTest(name=name):
                tag = re.search(rf'<(?:input|select)[^>]* name="{name}"[^>]*>', html)
                if tag is None:
                    tag = re.search(rf'<(?:input|select) name="{name}"[^>]*>', html)
                self.assertIn(css_class, tag[0])


class StaleDataTest(TestCase):
    """Changes need to be visible without restarting the application."""

    def test_new_group_is_listed(self):
        event = EventFactory()
        self.client.force_login(SuperUserFactory())
        self.client.get(event.get_absolute_url())
        group = GroupFactory(name="Brand new", type=Group.GroupType.GROUP)
        response = self.client.get(event.get_absolute_url())
        self.assertIn(group, response.context["groups"])

    def test_new_list_view_filter_is_used(self):
        list(ListView().filters)
        list_view_filter = ListViewFilterFactory(enabled=True)
        self.assertIn(list_view_filter, list(ListView().filters))


class HiddenEventTest(TestCase):
    def test_hidden_events_are_listed_with_permission(self):
        event = EventFactory(visible=False)
        role = RoleFactory.create(permissions=["view_hidden_events"])
        self.assertIn(event, Event.objects.viewable(UserFactory(groups=[role])))
        self.assertNotIn(event, Event.objects.viewable(UserFactory()))


class EditableEventTest(TestCase):
    """The permissions for booking on closed events need to have an effect."""

    def check(self, event, permission):
        role = RoleFactory.create(permissions=[permission])
        self.assertIn(event, Event.objects.editable(UserFactory(groups=[role])))
        self.assertNotIn(event, Event.objects.editable(UserFactory()))

    def test_locked_event(self):
        event = EventFactory(
            locked=True,
            booking_end=now() + timedelta(days=1),
            privileged_booking_end=now() + timedelta(days=2),
        )
        self.check(event, "book_on_locked_events")

    def test_privileged_event(self):
        event = EventFactory(
            locked=False,
            booking_start=now() - timedelta(days=2),
            booking_end=now() - timedelta(days=1),
            privileged_booking_end=now() + timedelta(days=1),
        )
        self.check(event, "book_on_privileged_events")

    def test_no_event(self):
        self.assertFalse(UserFactory().has_perm("booking.book_on_event"))
        self.assertFalse(UserFactory().has_perm("booking.book_on_event", None))

    def create_event_that_is_not_started(self):
        return EventFactory(
            booking_start=now() + timedelta(days=1),
            booking_end=now() + timedelta(days=2),
            privileged_booking_end=now() + timedelta(days=3),
        )

    def test_event_that_is_not_started(self):
        self.check(self.create_event_that_is_not_started(), "book_on_locked_events")

    def test_cannot_book_before_start(self):
        event = self.create_event_that_is_not_started()
        role = RoleFactory.create(permissions=["book_on_locked_events"])
        for roles, status_code, name in [([], 403, "Old"), ([role], 200, "New")]:
            with self.subTest(roles=roles):
                user = UserFactory(groups=roles)
                game = GameFactory(creator=user, event=event, name="Old")
                self.client.force_login(user)
                response = self.client.post(
                    reverse("booking:api:edit_game", args=[game.pk]),
                    {
                        "name": "New",
                        "day": game.day,
                        "group": game.group.pk,
                        "event": event.pk,
                        "part_of_day": game.part_of_day,
                    },
                )
                self.assertEqual(response.status_code, status_code)
                game.refresh_from_db()
                self.assertEqual(game.name, name)


class ExcelExportTest(TestCase):
    def export(self, **kwargs):
        user = SuperUserFactory()
        booking = BookingFactory(game=GameFactory(creator=user), **kwargs)
        self.client.force_login(user)
        response = self.client.get(
            reverse(
                "booking:api:excel_event",
                args=[booking.game.event.slug, booking.game.group.slug],
            )
        )
        self.assertEqual(response.status_code, 200)
        return response, load_workbook(io.BytesIO(response.content)).active

    def test_fraction_as_amount(self):
        _, sheet = self.export(amount="½")
        self.assertEqual(sheet["C2"].value, "½")

    def test_number_as_amount(self):
        _, sheet = self.export(amount="12")
        self.assertEqual(sheet["C2"].value, 12)

    def test_comment_is_not_a_formula(self):
        _, sheet = self.export(comment="=1+1")
        self.assertEqual(sheet["L2"].data_type, "s")

    def test_filename_is_quoted(self):
        response, _ = self.export()
        self.assertRegex(response["Content-Disposition"], r'filename="[^"]+\.xlsx"|\*=')


class PageTest(TestCase):
    def test_group_button_is_closed_without_permission(self):
        self.client.force_login(UserFactory())
        response = self.client.get(EventFactory().get_absolute_url())
        self.assertContains(
            response, '<button class="btn btn-outline-secondary"\n', html=False
        )

    def test_logout(self):
        self.client.force_login(UserFactory())
        response = self.client.get(EventFactory().get_absolute_url())
        self.assertContains(response, 'method="post" action="/users/logout/"')
        self.client.post("/users/logout/")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_sentinel_user_is_reused_in_other_language(self):
        group = GroupFactory()
        sentinel = get_sentinel_user(group)
        # The name is in the language of the user that caused the creation
        sentinel.first_name = "Name in another language"
        sentinel.save()
        self.assertEqual(get_sentinel_user(group), sentinel)

    def test_link_for_custom_material_is_encoded(self):
        user = SuperUserFactory()
        booking = BookingFactory(
            game=GameFactory(creator=user), material=None, custom_material="Rope & tape"
        )
        self.client.force_login(user)
        response = self.client.get(booking.game.event.get_absolute_url())
        self.assertContains(response, "?name=Rope%20%26%20tape")

    def test_camera_page_shows_current_event(self):
        event = EventFactory()
        MaterialFactory()
        self.client.force_login(SuperUserFactory())
        response = self.client.get(reverse("camera:index"))
        self.assertContains(response, event.name)


class CatalogTest(TestCase):
    def setUp(self):
        self.client.force_login(UserFactory())

    @english
    def test_lendable_stock_text(self):
        for stock, verb in [("0.50", "is"), ("1.00", "is"), ("1.50", "are")]:
            with self.subTest(stock=stock):
                material = MaterialFactory(
                    stock_value="5.00", lendable_stock_value=stock, lendable=True
                )
                response = self.client.get(
                    reverse("catalog:material", args=[material.pk]),
                )
                self.assertRegex(
                    response.content.decode(), rf"\(of which [^)]* {verb} lendable\)"
                )

    def test_list_has_no_script_from_description(self):
        MaterialFactory(description="<p>Rope</p><script>steal()</script>")
        response = self.client.get(reverse("catalog:catalog"))
        self.assertContains(response, "Rope")
        self.assertNotContains(response, "steal()")
