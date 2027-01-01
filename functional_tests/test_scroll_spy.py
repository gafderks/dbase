from datetime import timedelta

from django.urls import reverse
from selenium.webdriver.common.by import By

from booking.models import PartOfDay
from booking.tests.factories import BookingFactory, EventFactory, GameFactory
from functional_tests.base import FunctionalTest
from functional_tests.game_view_page import GameViewPage
from tests.utils import english
from users.tests.factories import SuperUserFactory


@english
class ScrollSpyTest(FunctionalTest):
    """The navigation at the top and next to the days shows what is on the screen."""

    def setUp(self):
        super().setUp()
        self.browser.set_window_size(1400, 700)
        self.user = SuperUserFactory()
        self.event = EventFactory()
        self.event.refresh_from_db()  # Converts the datetimes to dates
        self.days = [self.event.event_start + timedelta(days=i) for i in range(3)]
        self.games = {
            (day, part_of_day): GameFactory(
                event=self.event, creator=self.user, day=day, part_of_day=part_of_day
            )
            for day in self.days
            for part_of_day in [PartOfDay.MORNING, PartOfDay.EVENING]
        }
        for game in self.games.values():
            BookingFactory.create_batch(4, game=game)
        self.create_pre_authenticated_session(self.user)

    def open_page(self, view, group):
        self.browser.get(
            self.live_server_url + reverse(view, args=[self.event.slug, group])
        )

    def scroll_past(self, element_id, pixels=0):
        """Scrolls until the element is just below the bar with the days."""
        self.browser.execute_script(
            "const top = document.getElementById(arguments[0])"
            ".getBoundingClientRect().top;"
            "window.scrollBy({top: top - 80 + arguments[1], behavior: 'instant'});",
            element_id,
            pixels,
        )

    def check_active(self, day, *menu_targets):
        def get_active(selector):
            return [
                link.get_attribute("href").split("#")[1]
                for link in self.browser.find_elements(
                    By.CSS_SELECTOR, f"{selector} .nav-link.active"
                )
            ]

        def check():
            self.assertEqual(
                get_active("#scroll_pills"), [f"day{day.isoformat()}"] if day else []
            )
            self.assertEqual(get_active(".day-nav"), list(menu_targets))

        self.wait_for(check)

    def test_game_view(self):
        self.open_page("booking:event_games_group", self.user.group.slug)
        # No day is highlighted until it has been reached
        self.check_active(None)

        # The highlighted game is as readable as the highlighted day
        self.scroll_past(f"game{next(iter(self.games.values())).pk}")
        self.wait_for(
            lambda: self.assertEqual(
                *[
                    self.browser.find_element(
                        By.CSS_SELECTOR, link
                    ).value_of_css_property("background-color")
                    for link in [
                        "#scroll_pills .active",
                        ".day-nav .active:not(.active-secondary)",
                    ]
                ]
            )
        )

        # Down through the page and back up again
        steps = list(self.games.items())
        for (day, part_of_day), game in steps + steps[::-1]:
            with self.subTest(day=day, part_of_day=part_of_day):
                # Also if the heading of the day is not visible anymore
                self.scroll_past(f"game{game.pk}", 100)
                self.check_active(
                    day, f"{day.isoformat()}{part_of_day}", f"game{game.pk}"
                )

        # Back at the top of the page
        self.browser.execute_script("window.scrollTo({top: 0, behavior: 'instant'});")
        self.check_active(None)

    def test_list_view(self):
        self.open_page("booking:event_list_group", "all")
        for day in self.days[:2]:
            for part_of_day in [PartOfDay.MORNING, PartOfDay.EVENING]:
                target = f"{day.isoformat()}{part_of_day}"
                with self.subTest(target=target):
                    self.scroll_past(f"list{target}None", 50)
                    self.check_active(day, target, f"list{target}None")

    def test_links(self):
        self.open_page("booking:event_games_group", self.user.group.slug)
        day = self.days[1]
        self.browser.find_element(
            By.CSS_SELECTOR, f"#scroll_pills [href='#day{day.isoformat()}']"
        ).click()
        self.wait_for(
            lambda: self.assertEqual(
                self.browser.find_element(
                    By.CSS_SELECTOR, "#scroll_pills .active"
                ).get_attribute("href")[-10:],
                day.isoformat(),
            )
        )
        game = self.games[day, PartOfDay.EVENING]
        self.browser.find_element(
            By.CSS_SELECTOR, f".day-nav [href='#game{game.pk}']"
        ).click()
        self.check_active(
            day, f"{day.isoformat()}{PartOfDay.EVENING}", f"game{game.pk}"
        )

    def test_new_game(self):
        self.open_page("booking:event_games_group", self.user.group.slug)
        day = self.days[1]
        game_id = GameViewPage(self).add_game(day, PartOfDay.NIGHT, "Night game")
        self.scroll_past(f"game{game_id}")
        self.check_active(day, f"{day.isoformat()}{PartOfDay.NIGHT}", f"game{game_id}")
