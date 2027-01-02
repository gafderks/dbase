from collections import defaultdict

from booking.filters import BookingFilter
from booking.models import Booking, PartOfDay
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

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Get the bookings for this event and group, also apply filter from UI
        current_event = context["current_event"]
        bookings = BookingFilter(
            self.request.GET,
            request=self.request,
            queryset=Booking.objects.select_related(
                "material",
                "game__event",
                "game__group",
            )
            .prefetch_related("material__categories")
            .filter(
                game__event=current_event,
                **self.get_group_filter(context["current_group"], "game__")
            )
            # Bookings of the same material stay in this order
            .order_by("pk"),
        )

        # Load all bookings at once, a query for every part of day is slow
        bookings_per_part_of_day = defaultdict(list)
        for booking in self.get_bookings(bookings):
            game = booking.game
            bookings_per_part_of_day[game.day, game.part_of_day].append(booking)

        # Arrange the bookings in lists using the ListViewFilters per day and part of
        #  day
        list_view = ListView()
        list_views = {
            day: {
                part_of_day: list_view.get_lists(
                    bookings_per_part_of_day[day, part_of_day]
                )
                for part_of_day, _ in PartOfDay.PART_OF_DAY_CHOICES
            }
            for day in current_event.days
        }

        context.update({"list_views": list_views, "filter": bookings})

        return context
