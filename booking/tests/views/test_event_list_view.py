from unittest.mock import patch

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from booking.models import PartOfDay
from booking.tests.factories import (
    BookingFactory,
    CategoryFactory,
    EventFactory,
    GameFactory,
)
from booking.tests.factories.list_view_filter import ListViewFilterFactory
from users.tests.factories import SuperUserFactory, UserFactory


class EventListViewTest(TestCase):
    ####################################################################################
    # Tests for EventListView.get_context_data
    ####################################################################################

    def test_lists_and_bookings_in_context(self):
        game = GameFactory()
        bookings = BookingFactory.create_batch(5, game=game)
        self.client.force_login(game.creator)
        response = self.client.get(
            reverse(
                "booking:event_list_group",
                kwargs={
                    "event_slug": game.event.slug,
                    "group_slug": game.creator.group.slug,
                },
            ),
        )
        # There are no ListViewFilters, hence all bookings should be part of the
        #  leftover ListView.
        lv, lv_bookings = response.context["list_views"][game.day][game.part_of_day][0]
        self.assertCountEqual(
            bookings, lv_bookings, "not all bookings are part of the leftover listview"
        )
        self.assertTemplateUsed(response, "booking/event/list-view.html")

    # Tests BookingFilter
    def test_filtered_bookings_not_in_context(self):
        game = GameFactory()
        bookings_gm = BookingFactory.create_batch(3, game=game, material__gm=True)
        bookings_no_gm = BookingFactory.create_batch(2, game=game, material__gm=False)
        self.client.force_login(game.creator)
        response = self.client.get(
            reverse(
                "booking:event_list_group",
                kwargs={
                    "event_slug": game.event.slug,
                    "group_slug": game.creator.group.slug,
                },
            )
            + "?gm=True",
        )
        # There are no ListViewFilters, hence all bookings should be part of the
        #  leftover ListView.
        lv, lv_bookings = response.context["list_views"][game.day][game.part_of_day][0]
        for booking in bookings_gm:
            self.assertIn(booking, lv_bookings, "filtered booking is not in listview")
        for booking in bookings_no_gm:
            self.assertNotIn(
                booking, lv_bookings, "excluded booking is part of listview"
            )
        self.assertTemplateUsed(response, "booking/event/list-view.html")

    @patch("django.contrib.auth.backends.ModelBackend.has_perm")
    def test_bookings_from_different_groups_combined_in_group_all(self, mock_has_perm):
        mock_has_perm.return_value = True
        # Create two bookings and games at the same moment and for the same event, but
        #  with a different group.
        booking1 = BookingFactory()
        booking2 = BookingFactory(
            game__event=booking1.game.event,
            game__day=booking1.game.day,
            game__part_of_day=booking1.game.part_of_day,
        )
        self.assertNotEqual(booking1.game.group, booking2.game.group)
        bookings = [booking1, booking2]
        user = UserFactory()
        self.client.force_login(user)
        response = self.client.get(
            reverse(
                "booking:event_list_group",
                kwargs={
                    "event_slug": booking1.game.event.slug,
                    "group_slug": "all",
                },
            )
        )
        # There are no ListViewFilters, hence all bookings should be part of the
        #  leftover ListView.
        lv, lv_bookings = response.context["list_views"][booking1.game.day][
            booking1.game.part_of_day
        ][0]
        self.assertCountEqual(
            lv_bookings,
            bookings,
            "bookings for different groups are not combined in the list view",
        )
        self.assertTemplateUsed(response, "booking/event/list-view.html")
        mock_has_perm.assert_any_call(user, "booking.view_others_groups_bookings", None)

    def test_bookings_are_in_their_own_day_and_part_of_day(self):
        event = EventFactory()
        event.refresh_from_db()  # Converts the datetimes to dates
        bookings = [
            BookingFactory(
                game__event=event, game__day=day, game__part_of_day=part_of_day
            )
            for day, part_of_day in [
                (event.event_start, PartOfDay.MORNING),
                (event.event_start, PartOfDay.EVENING),
                (event.event_end, PartOfDay.MORNING),
            ]
        ]
        # Bookings of other events should not be shown
        BookingFactory(game__day=event.event_start, game__part_of_day=PartOfDay.MORNING)

        self.client.force_login(SuperUserFactory())
        response = self.client.get(
            reverse("booking:event_list_group", args=[event.slug, "all"])
        )
        shown = {
            (day, part_of_day): [booking for _, lst in lists for booking in lst]
            for day, parts_of_day in response.context["list_views"].items()
            for part_of_day, lists in parts_of_day.items()
            if lists
        }
        self.assertEqual(
            shown, {(b.game.day, b.game.part_of_day): [b] for b in bookings}
        )

    def test_number_of_queries_does_not_depend_on_bookings(self):
        category = CategoryFactory()
        ListViewFilterFactory(included_categories=[category])
        ListViewFilterFactory(excluded_categories=[CategoryFactory()], gm=True)
        event = EventFactory()
        url = reverse("booking:event_list_group", args=[event.slug, "all"])
        self.client.force_login(SuperUserFactory())

        def add_bookings():
            for part_of_day in [PartOfDay.MORNING, PartOfDay.EVENING]:
                BookingFactory(
                    game__event=event,
                    game__day=event.event_start,
                    game__part_of_day=part_of_day,
                    material__categories=[category],
                )

        def count_queries():
            with CaptureQueriesContext(connection) as queries:
                self.assertEqual(self.client.get(url).status_code, 200)
            return len(queries)

        add_bookings()
        count_queries()  # The first request fills caches
        before = count_queries()
        for _ in range(3):
            add_bookings()
        self.assertEqual(count_queries(), before)
