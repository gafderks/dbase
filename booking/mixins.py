from booking.models import Material, Event, PartOfDay
from dbase.mixins import UserAlertMixin
from users.models import Group


class NavigationMixin(UserAlertMixin):
    """Adds a base context that is needed for the navigation and controls"""

    def get_navigation_context(self):
        viewable_events = Event.objects.viewable(self.request.user)
        return {
            "events": viewable_events,
            "current_event": viewable_events.first(),
            "materials_thumbprint": (
                Material.last_modification().isoformat()
                if Material.last_modification() is not None
                else "never"
            ),
        }

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.get_navigation_context())
        return context

    def get_alert_context(self):
        # The alert page has the navigation as well
        return self.get_navigation_context()


class BookingPageMixin(NavigationMixin):
    """Adds a base context that is needed for the booking controls"""

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            {
                "groups": Group.objects.filter(type=Group.GroupType.GROUP),
                "commissions": Group.objects.filter(type=Group.GroupType.COMMISSION),
                "parts_of_day": PartOfDay.PART_OF_DAY_CHOICES,
            }
        )
        return context
