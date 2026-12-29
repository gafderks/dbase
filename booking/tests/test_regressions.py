"""Tests for bugs that were found and fixed."""

from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils.timezone import now

from booking.models import Booking, Event, Game, PartOfDay
from booking.tests.factories import BookingFactory, EventFactory, GameFactory
from users.tests.factories import RoleFactory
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


class PageTest(TestCase):

    def test_logout(self):
        self.client.force_login(UserFactory())
        response = self.client.get(EventFactory().get_absolute_url())
        self.assertContains(response, 'method="post" action="/users/logout/"')
        self.client.post("/users/logout/")
        self.assertNotIn("_auth_user_id", self.client.session)
