from datetime import timedelta

from django.urls import reverse
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

from booking.models import PartOfDay
from booking.tests.factories import BookingFactory, EventFactory, GameFactory
from functional_tests.base import FunctionalTest
from functional_tests.game_view_page import GameViewPage
from users.tests.factories import SuperUserFactory


class EditGameTest(FunctionalTest):
    """The bookings of a game keep working after the game was changed."""

    def setUp(self):
        super().setUp()
        self.browser.set_window_size(1400, 900)
        user = SuperUserFactory()
        event = EventFactory()
        self.day = event.event_start + timedelta(days=1)
        self.game = GameFactory(
            event=event, creator=user, day=self.day, part_of_day=PartOfDay.MORNING
        )
        self.booking = BookingFactory(game=self.game, amount="1")
        self.create_pre_authenticated_session(user)
        self.browser.get(
            self.live_server_url
            + reverse("booking:event_games_group", args=[event.slug, user.group.slug])
        )
        self.page = GameViewPage(self)
        self.page.edit_game(self.game.pk, self.day, PartOfDay.MORNING, "Renamed")

    def find(self, selector):
        return self.browser.find_element(By.CSS_SELECTOR, selector)

    def test_edit_booking(self):
        row = f'tr.booking[data-id="{self.booking.pk}"]'
        self.page.hover_then_click(
            self.find(row), self.find(f"{row} .show-md .edit-booking")
        )
        self.wait_for(
            lambda: self.assertTrue(self.find(f"{row} [name=amount]").is_displayed())
        )
        field = self.find(f"{row} [name=amount]")
        field.clear()
        field.send_keys("2", Keys.ENTER)
        self.wait_for(
            lambda: self.assertEqual(self.find(f"{row} .booking-amount").text, "2")
        )

    def test_check_all_bookings(self):
        self.find(f"#check-all-{self.game.pk}").click()
        self.assertTrue(self.find(f"#check-booking-{self.booking.pk}").is_selected())
