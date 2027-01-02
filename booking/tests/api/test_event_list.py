from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils.timezone import now

from booking.models import Booking, PartOfDay
from booking.tests.factories import (
    BookingFactory,
    EventFactory,
    GameFactory,
    MaterialFactory,
)
from users.tests.factories import RoleFactory, SuperUserFactory, UserFactory


class EventListTestCase(TestCase):
    def setUp(self):
        self.event = EventFactory(
            booking_start=now() - timedelta(days=1),
            booking_end=now() + timedelta(days=1),
            privileged_booking_end=now() + timedelta(days=2),
        )
        self.day = self.event.event_start
        self.user = UserFactory()
        self.game = self.create_game(creator=self.user, name="Hide and seek")
        self.client.force_login(self.user)

    def create_game(self, **kwargs):
        return GameFactory(
            **{
                "event": self.event,
                "day": self.day,
                "part_of_day": PartOfDay.MORNING,
                **kwargs,
            }
        )

    def lock_event(self):
        self.event.booking_end = now() - timedelta(hours=2)
        self.event.privileged_booking_end = now() - timedelta(hours=1)
        self.event.save()

    def url(self, name, group=None, day=None, part_of_day=PartOfDay.MORNING):
        return reverse(
            f"booking:api:{name}",
            args=[
                self.event.slug,
                group or self.user.group.slug,
                day or self.day.isoformat(),
                part_of_day,
            ],
        )

    def new_game_url(self, group):
        url = reverse("booking:event_games_group", args=[self.event.slug, group.slug])
        return f"{url}#{self.day.isoformat()}new"


class NewBookingTest(EventListTestCase):
    def get_form(self, **kwargs):
        response = self.client.get(self.url("new_list_booking", **kwargs))
        return response.json()["form_html"]

    def post(self, game, group=None):
        return self.client.post(
            self.url("new_list_booking", group),
            {"game": game.pk, "material": MaterialFactory().pk, "amount": "3"},
        )

    def test_form_has_games_of_part_of_day(self):
        other_games = [
            self.create_game(creator=self.user, part_of_day=PartOfDay.EVENING),
            self.create_game(creator=self.user, day=self.day + timedelta(days=1)),
            self.create_game(creator=self.user, event=EventFactory()),
            self.create_game(),  # of another group
        ]
        html = self.get_form()
        # The only game is selected already
        self.assertInHTML(
            f'<option value="{self.game.pk}" selected>Hide and seek</option>', html
        )
        for game in other_games:
            self.assertNotIn(f'value="{game.pk}"', html)
        self.assertIn(f'href="{self.new_game_url(self.user.group)}"', html)

    def test_no_game_is_selected_if_there_are_more(self):
        self.create_game(creator=self.user)
        html = self.get_form()
        self.assertInHTML(
            f'<option value="{self.game.pk}">Hide and seek</option>', html
        )

    def test_form_for_all_groups_shows_groups(self):
        other_game = self.create_game()
        # The link leads to the own group, if there is one
        for user, has_link in [
            (SuperUserFactory(), True),
            (SuperUserFactory(group=None), False),
        ]:
            with self.subTest(has_link=has_link):
                self.client.force_login(user)
                html = self.get_form(group="all")
                for game in [self.game, other_game]:
                    self.assertIn(f'<optgroup label="{game.group.name}">', html)
                    self.assertIn(f'value="{game.pk}"', html)
                self.assertEqual("href" in html, has_link)
                if has_link:
                    self.assertIn(self.new_game_url(user.group), html)

    def test_can_add_booking(self):
        response = self.post(self.game).json()
        self.assertTrue(response["success"])
        booking = Booking.objects.get()
        self.assertEqual(booking.game, self.game)
        self.assertEqual(booking.requester, self.user)
        self.assertIn(f'data-id="{booking.pk}"', response["booking_html"])

    def test_cannot_add_booking_to_other_games(self):
        for game in [
            self.create_game(),  # of another group
            self.create_game(creator=self.user, part_of_day=PartOfDay.EVENING),
        ]:
            response = self.post(game).json()
            self.assertFalse(response["success"])
            self.assertIn("invalid-feedback", response["form_html"])
        self.assertFalse(Booking.objects.exists())

    def test_viewing_other_groups_is_not_enough(self):
        role = RoleFactory(permissions=["view_others_groups_bookings"])
        self.client.force_login(UserFactory(groups=[role]))
        response = self.post(self.game, self.game.group.slug)
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Booking.objects.exists())

    def test_cannot_add_booking_to_locked_event(self):
        self.lock_event()
        self.assertEqual(self.post(self.game).status_code, 403)
        self.assertFalse(Booking.objects.exists())

    def test_unknown_urls(self):
        for kwargs in [
            {"day": "yesterday"},
            {"day": (self.event.event_end + timedelta(days=1)).isoformat()},
            {"part_of_day": "XX"},
        ]:
            with self.subTest(**kwargs):
                url = self.url("new_list_booking", **kwargs)
                self.assertEqual(self.client.get(url).status_code, 404)


class ListsTest(EventListTestCase):
    def test_returns_lists_of_part_of_day(self):
        booking = BookingFactory(game=self.game)
        other = BookingFactory(
            game=self.create_game(creator=self.user, part_of_day=PartOfDay.EVENING)
        )
        data = self.client.get(self.url("event_lists")).json()
        self.assertIn(f'data-id="{booking.pk}"', data["lists_html"])
        self.assertNotIn(f'data-id="{other.pk}"', data["lists_html"])
        # The navigation is for the whole day
        for part_of_day in [PartOfDay.MORNING, PartOfDay.EVENING]:
            self.assertIn(f'href="#{self.day}{part_of_day}"', data["nav_html"])

    def test_applies_filter(self):
        shown = BookingFactory(game=self.game, workweek=True)
        hidden = BookingFactory(game=self.game, workweek=False)
        response = self.client.get(self.url("event_lists"), {"workweek": "True"})
        html = response.json()["lists_html"]
        self.assertIn(f'data-id="{shown.pk}"', html)
        self.assertNotIn(f'data-id="{hidden.pk}"', html)

    def test_cannot_view_other_groups(self):
        url = self.url("event_lists", group=GameFactory().group.slug)
        self.assertEqual(self.client.get(url).status_code, 403)


class ListPageTest(EventListTestCase):
    def get_page(self, group=None):
        return self.client.get(
            reverse(
                "booking:event_list_group",
                args=[self.event.slug, group or self.user.group.slug],
            )
        )

    def test_button_only_for_parts_of_day_with_games(self):
        page = self.get_page()
        self.assertContains(page, 'class="add-booking ', count=1)
        self.assertContains(page, self.url("new_list_booking"))

    def test_button_for_all_groups(self):
        self.client.force_login(SuperUserFactory())
        page = self.get_page("all")
        self.assertContains(page, 'class="add-booking ', count=1)

    def test_days_without_games_link_to_game_view(self):
        user = SuperUserFactory()
        for user, group, linked_group in [
            (self.user, None, self.user.group),
            # There is no game view for all groups, so this links to the own group
            (user, "all", user.group),
            (SuperUserFactory(group=None), "all", None),
        ]:
            with self.subTest(group=group, linked_group=linked_group):
                self.client.force_login(user)
                page = self.get_page(group or user.group.slug)
                days = self.event.days[1:] if linked_group else []
                self.assertContains(page, "add-game-link", count=len(days))
                for day in days:
                    url = reverse(
                        "booking:event_games_group",
                        args=[self.event.slug, linked_group.slug],
                    )
                    self.assertContains(page, f'href="{url}#day{day.isoformat()}"')

    def test_nothing_if_user_cannot_edit(self):
        self.lock_event()
        page = self.get_page()
        self.assertEqual(page.status_code, 200)
        self.assertNotContains(page, "add-booking")
        self.assertNotContains(page, "add-game-link")
