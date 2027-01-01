from datetime import datetime, timezone

from django.test import TestCase

from booking.tests.factories import EventFactory


class EventFactoryTest(TestCase):
    def test_dates_are_the_same_after_saving(self):
        # It is already the next day in Amsterdam
        event = EventFactory(
            privileged_booking_end=datetime(2027, 1, 30, 23, 30, tzinfo=timezone.utc)
        )
        dates = event.event_start, event.event_end
        event.refresh_from_db()
        self.assertEqual(dates, (event.event_start, event.event_end))
