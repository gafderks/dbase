from datetime import date, timedelta

from django.test import TestCase
from django.utils.html import strip_tags
from django.utils.timezone import now

from booking.tests.factories import EventFactory
from tests.utils import english
from users.tests.factories import SuperUserFactory


@english
class EventDatesTest(TestCase):
    """The top of the page shows the period of the event and the relevant deadline."""

    def setUp(self):
        self.client.force_login(SuperUserFactory())

    def get_text(self, css_class, tag, **kwargs):
        """Returns the text of the element with the class on the page of a new event."""
        response = self.client.get(
            EventFactory(**kwargs).get_absolute_url(), follow=True
        )
        self.assertEqual(response.status_code, 200)
        html = response.content.decode().split(f'class="{css_class} ', 1)[1]
        text = strip_tags(html.split(">", 1)[1].split(f"</{tag}>", 1)[0])
        return " ".join(text.split())

    def test_deadline(self):
        # Half an hour extra, as the time is rounded down
        days = [now() + timedelta(days=i, minutes=30) for i in range(-4, 5)]
        for start, end, privileged_end, locked, expected in [
            (1, 2, 3, False, "opens 1 day from now"),
            (-1, 2, 3, False, "2 days left"),
            (-2, -1, 3, False, "Privileged: 3 days left"),
            (-3, -2, -1, False, ""),
            (-1, 2, 3, True, ""),
        ]:
            with self.subTest(expected=expected, locked=locked):
                text = self.get_text(
                    "booking-deadline",
                    "div",
                    booking_start=days[start + 4],
                    booking_end=days[end + 4],
                    privileged_booking_end=days[privileged_end + 4],
                    locked=locked,
                )
                self.assertEqual(text.split(",")[0], expected)

    def test_period(self):
        for first, last, expected in [
            (date(2027, 2, 17), date(2027, 2, 21), "17 – 21 February 2027"),
            (date(2027, 2, 27), date(2027, 3, 2), "27 February – 2 March 2027"),
            (date(2026, 12, 30), date(2027, 1, 2), "30 December 2026 – 2 January 2027"),
            (date(2027, 2, 17), date(2027, 2, 17), "17 February 2027"),
        ]:
            with self.subTest(expected=expected):
                self.assertEqual(
                    self.get_text(
                        "event-period", "p", event_start=first, event_end=last
                    ),
                    expected,
                )
