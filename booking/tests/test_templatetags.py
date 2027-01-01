from django.test import SimpleTestCase
from django.utils import translation

from booking.templatetags.durations import join_with_and


class JoinWithAndTest(SimpleTestCase):
    def test_joins_two_parts(self):
        with translation.override("en"):
            self.assertEqual(join_with_and("2 weeks, 3 days"), "2 weeks and 3 days")

    def test_keeps_single_part(self):
        with translation.override("en"):
            self.assertEqual(join_with_and("2 weeks"), "2 weeks")
