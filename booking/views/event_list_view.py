from collections import defaultdict

from django.urls import reverse

from booking.filters import BookingFilter
from booking.models import Booking, Game, PartOfDay
from booking.models.list_view_filter import ListView
from booking.views import EventView


class EventListView(EventView):
    template_name = "booking/event/list-view.html"

    def get_bookings(self, booking_filter):
        """
        Returns the bookings to show.
        :param BookingFilter booking_filter: filter from the UI
        :return QuerySet[Booking]: bookings
        """
        return booking_filter.qs

    def get_booking_filter(self, event, group, **filters):
        """
        Returns the filter from the UI, applied to the bookings of an event and group.
        :param Event event: event
        :param Group group: Group | None
        :param filters: additional filters for the bookings
        :return BookingFilter:
        """
        return BookingFilter(
            self.request.GET,
            request=self.request,
            queryset=Booking.objects.select_related(
                "material",
                "game__event",
                "game__group",
            )
            .prefetch_related("material__categories")
            .filter(
                game__event=event,
                **self.get_group_filter(group, "game__"),
                **filters,
            )
            # Bookings of the same material stay in this order
            .order_by("pk"),
        )

    def get_list_views(self, booking_filter, days):
        """
        Arranges the bookings in lists using the ListViewFilters per day and part of day.
        :param BookingFilter booking_filter: filter from the UI
        :param list[date] days: days to return
        :return dict[date, dict[str, list]]: lists per day and part of day
        """
        # Load all bookings at once, a query for every part of day is slow
        bookings_per_part_of_day = defaultdict(list)
        for booking in self.get_bookings(booking_filter):
            game = booking.game
            bookings_per_part_of_day[game.day, game.part_of_day].append(booking)

        list_view = ListView()
        return {
            day: {
                part_of_day: list_view.get_lists(
                    bookings_per_part_of_day[day, part_of_day]
                )
                for part_of_day, _ in PartOfDay.PART_OF_DAY_CHOICES
            }
            for day in days
        }

    def get_bookable_games(self, event, group, **filters):
        """
        Returns the games that the user may add bookings to.
        :param Event event: event
        :param Group group: Group | None
        :param filters: additional filters for the games
        :return list[Game]: games, sorted by group
        """
        user = self.request.user
        if not user.has_perm("booking.book_on_event", event):
            return []
        games = (
            Game.objects.select_related("event", "group")
            .filter(event=event, **self.get_group_filter(group), **filters)
            .order_by("group__name", "group", "day", "part_of_day", "order")
        )
        return [game for game in games if user.has_perm("booking.book_on_game", game)]

    def get_game_view_url(self, event, group):
        """
        Returns the link to the game view, for adding games. There is no game view for
        all groups, so that links to the group of the user.
        :param Event event: event
        :param Group group: Group | None
        :return str: link, or None if the user cannot add a game
        """
        user = self.request.user
        group = group or user.group
        if (
            group is None
            or not user.has_perm("booking.book_on_event", event)
            or not user.has_perm("booking.add_group_game", group)
        ):
            return None
        return reverse("booking:event_games_group", args=[event.slug, group.slug])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        event, group = context["current_event"], context["current_group"]

        booking_filter = self.get_booking_filter(event, group)
        bookable_parts_of_day = defaultdict(set)
        for game in self.get_bookable_games(event, group):
            bookable_parts_of_day[game.day].add(game.part_of_day)

        context.update(
            {
                "list_views": self.get_list_views(booking_filter, event.days),
                "filter": booking_filter,
                "bookable_parts_of_day": bookable_parts_of_day,
                "game_view_url": self.get_game_view_url(event, group),
            }
        )

        return context
