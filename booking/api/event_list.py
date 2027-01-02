import uuid
from datetime import date

from crispy_forms.utils import render_crispy_form
from django.core.exceptions import PermissionDenied
from django.http import Http404, JsonResponse
from django.template.context_processors import csrf
from django.template.loader import render_to_string

from booking.forms import ListBookingForm
from booking.models import Booking, PartOfDay
from booking.views import EventListView


class PartOfDayView(EventListView):
    """Base for the views that concern a single part of day of the list view."""

    http_method_names = ["get", "head", "options"]

    def setup(self, request, *args, **kwargs):
        super().setup(request, *args, **kwargs)
        self.part_of_day = kwargs["part_of_day"]

    def load(self):
        """Retrieves the objects from the URL and checks if the user may view them"""
        self.event = self.get_requested_event(self.kwargs["event_slug"])
        self.group = self.get_requested_group(self.kwargs["group_slug"])
        try:
            self.day = date.fromisoformat(self.kwargs["day"])
        except ValueError:
            raise Http404("Invalid day")
        if self.day not in self.event.days:
            raise Http404("The day is not part of the event")
        if self.part_of_day not in dict(PartOfDay.PART_OF_DAY_CHOICES):
            raise Http404("Unknown part of day")


class ListsView(PartOfDayView):
    """
    Returns the lists of a part of day, and the navigation of that day. The parameters
    are the same as those of the list view.
    """

    def get(self, request, *args, **kwargs):
        self.load()
        booking_filter = self.get_booking_filter(
            self.event, self.group, game__day=self.day
        )
        context = {
            "current_event": self.event,
            "current_group": self.group,
            "day": self.day,
            "parts_of_day": PartOfDay.PART_OF_DAY_CHOICES,
            "list_views": self.get_list_views(booking_filter, [self.day])[self.day],
            "code": self.part_of_day,
        }
        return JsonResponse(
            {
                "lists_html": render_to_string(
                    "booking/partials/list-view-lists.html", context, request=request
                ),
                "nav_html": render_to_string(
                    "booking/partials/day-nav.html", context, request=request
                ),
            }
        )


class NewBookingView(PartOfDayView):
    """
    View for adding a booking from the list view. Here the user chooses the game, from
    the games in the part of day. A GET request returns the form.
    """

    http_method_names = ["get", "post", "head", "options"]

    def get_form(self, data=None):
        self.load()
        games = self.get_bookable_games(
            self.event, self.group, day=self.day, part_of_day=self.part_of_day
        )
        if not games:
            raise PermissionDenied("There are no games that the user may book on")
        game_view_url = self.get_game_view_url(self.event, self.group)
        return ListBookingForm(
            data,
            instance=Booking(requester=self.request.user),
            # The page can have several of these forms
            auto_id="id_%s_" + uuid.uuid4().hex,
            games=games,
            show_groups=self.group is None,
            action=self.request.path,
            new_game_url=(
                game_view_url and f"{game_view_url}#{self.day.isoformat()}new"
            ),
        )

    def render_form(self, form):
        return JsonResponse(
            {
                "success": False,
                "form_html": render_crispy_form(form, context=csrf(self.request)),
            }
        )

    def get(self, request, *args, **kwargs):
        return self.render_form(self.get_form())

    def post(self, request, *args, **kwargs):
        # The form only accepts games that the user may book on
        form = self.get_form(request.POST)
        if not form.is_valid():
            return self.render_form(form)
        booking = form.save()
        return JsonResponse(
            {
                "success": True,
                "booking_html": render_to_string(
                    "booking/partials/booking-item.html",
                    {
                        "booking": booking,
                        "include_game": True,
                        "include_group": self.group is None,
                    },
                    request=request,
                ),
            }
        )
