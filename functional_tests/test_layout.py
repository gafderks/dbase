from datetime import timedelta

from django.utils.timezone import now

from booking.tests.factories import EventFactory, GameFactory
from functional_tests.base import FunctionalTest
from users.tests.factories import SuperUserFactory

# Returns the descriptions of visible fields that overlap in the same form
FIND_OVERLAP = """
const overlaps = [];
for (const form of document.querySelectorAll('form.game-form, form.booking-form')) {
  const boxes = [...form.querySelectorAll('input, select, .form-check-label, .btn')]
    .filter(e => e.offsetParent)
    .map(e => [e.name || e.className, e.getBoundingClientRect()])
    .filter(([, box]) => box.width > 1 && box.height > 1);
  boxes.forEach(([a, p], i) => boxes.slice(i + 1).forEach(([b, q]) => {
    if (p.left < q.right - 1 && q.left < p.right - 1
        && p.top < q.bottom - 1 && q.top < p.bottom - 1) {
      overlaps.push(`${a} and ${b}`);
    }
  }));
}
return [...new Set(overlaps)];
"""

# Returns whether the fields for a new booking are next to each other
ARE_IN_ONE_ROW = """
const form = document.querySelector('.booking-form-create');
const fields = form.querySelectorAll('input:not([type=hidden]), .form-check-label');
const middles = [...fields].map(e => e.getBoundingClientRect())
  .map(box => (box.top + box.bottom) / 2);
return Math.max(...middles) - Math.min(...middles) < 5;
"""


class LayoutTest(FunctionalTest):
    def test_booking_forms_fit(self):
        user = SuperUserFactory()
        event = EventFactory(
            # A long random name does not fit in the navigation
            name="Summer camp",
            booking_end=now() + timedelta(days=1),
            privileged_booking_end=now() + timedelta(days=2),
        )
        GameFactory(event=event, creator=user, day=event.event_start)
        self.create_pre_authenticated_session(user)

        for width in [1400, 1000, 800, 500]:
            with self.subTest(width=width):
                self.browser.set_window_size(width, 900)
                self.browser.get(self.live_server_url + event.get_absolute_url())
                self.wait_for(
                    lambda: self.assertCSSElementExists(".booking-form .checkbox-field")
                )
                self.assertEqual(self.browser.execute_script(FIND_OVERLAP), [])
                if width == 1400:
                    self.assertTrue(self.browser.execute_script(ARE_IN_ONE_ROW))
                self.assertLessEqual(
                    self.browser.execute_script(
                        "return document.documentElement.scrollWidth"
                        " - document.documentElement.clientWidth"
                    ),
                    0,
                    "page is wider than the window",
                )
