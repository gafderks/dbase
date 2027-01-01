from datetime import timedelta

from django.urls import reverse
from selenium.webdriver.common.actions.action_builder import ActionBuilder
from selenium.webdriver.common.by import By

from booking.models import PartOfDay
from booking.tests.factories import EventFactory, GameFactory
from functional_tests.base import FunctionalTest
from functional_tests.game_view_page import GameViewPage
from users.tests.factories import SuperUserFactory


class MoveGameTest(FunctionalTest):
    def setUp(self):
        super().setUp()
        self.browser.set_window_size(1400, 900)
        user = SuperUserFactory()
        event = EventFactory()
        self.games = [
            GameFactory(
                event=event,
                creator=user,
                day=event.event_start + timedelta(days=1),
                part_of_day=PartOfDay.MORNING,
            )
            for _ in range(3)
        ]
        self.create_pre_authenticated_session(user)
        self.browser.get(
            self.live_server_url
            + reverse("booking:event_games_group", args=[event.slug, user.group.slug])
        )
        self.page = GameViewPage(self)

    def get_game_ids(self):
        return [
            int(game.get_attribute("data-id"))
            for game in self.browser.find_elements(By.CSS_SELECTOR, ".card.game")
        ]

    def test_tooltip_disappears(self):
        first, second, third = [game.pk for game in self.games]
        self.assertEqual(self.get_game_ids(), [first, second, third])
        card = self.browser.find_element(By.ID, f"game{first}")
        self.page.hover_then_click(
            card.find_element(By.CSS_SELECTOR, ".game-header"),
            card.find_element(By.CSS_SELECTOR, ".move-game-down"),
        )
        self.wait_for(
            lambda: self.assertEqual(self.get_game_ids(), [second, first, third])
        )
        # Move the mouse away from the games
        actions = ActionBuilder(self.browser)
        actions.pointer_action.move_to_location(1, 400)
        actions.perform()
        self.wait_for(
            lambda: self.assertEqual(
                self.browser.find_elements(By.CSS_SELECTOR, ".tooltip"), []
            )
        )
